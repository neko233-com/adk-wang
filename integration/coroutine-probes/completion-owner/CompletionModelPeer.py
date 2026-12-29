import asyncio,json,pathlib,sys,os,subprocess
root=pathlib.Path(__file__).resolve().parent
compiler=pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root.parent/"wang"
async def gate(mode):
    width=32 if mode=="good32" else 8;total=width if mode=="cancel" else width+2
    fixture_mode="good" if mode=="good32" else mode
    expected=width if mode=="stop" else total
    first=asyncio.Event();refill=asyncio.Event()
    arrived=set();finished=set();errors=[];active=0;peak=0;early=False;pending=set()
    async def expect_no_more(reader):
        # A cancelled/faulted client may close with unread synthetic H,
        # which legitimately resets TCP. Either terminal closure is fine;
        # a second synthetic HTTP write is not.
        try: assert await asyncio.wait_for(reader.read(1),3)==b""
        except (ConnectionResetError,BrokenPipeError): pass
    async def handler(reader,writer):
        nonlocal active,peak,early
        task=asyncio.current_task();pending.add(task);entered=False;i=None
        try:
            raw=await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"),4)
            lines=raw[:-4].split(b"\r\n");method,path,version=lines[0].split()
            i=int(path.rsplit(b"/",1)[1]);assert method==b"POST" and version==b"HTTP/1.1" and path==f"/job/{i}".encode()
            assert i<total and i not in arrived
            headers={}
            for line in lines[1:]:
                key,val=line.split(b":",1);key=key.lower();assert key not in headers;headers[key]=val.strip()
            assert headers[b"connection"]==b"close" and headers[b"content-type"]==b"application/json"
            assert b"authorization" not in headers
            size=int(headers[b"content-length"]);assert 0<size<=524288
            body=json.loads(await reader.readexactly(size))
            assert body["model"]=="provider/model" and body["messages"]==[{"role":"user","content":f"prompt-{i}"}]
            assert body.get("stream",False) is False
            active+=1;entered=True;peak=max(peak,active);arrived.add(i)
            if len(arrived)==width:first.set()
            if i==width:
                assert 0 not in finished;early=True;refill.set()
            await asyncio.wait_for(first.wait(),3)
            if mode not in ("cancel","stop") and i!=width-1: await asyncio.wait_for(refill.wait(),3)
            if mode=="stop" and i!=width-1:
                await expect_no_more(reader);finished.add(i);active-=1;entered=False;return
            if mode in ("panic","stop") and i==width-1:
                writer.write(b"H");await writer.drain();await expect_no_more(reader);finished.add(i);active-=1;entered=False;return
            if mode=="cancel" and i==4:
                assert await asyncio.wait_for(reader.read(1),2)==b"";finished.add(i);active-=1;entered=False;return
            if mode=="mixed" and i==6:finished.add(i);active-=1;entered=False;return
            if i==0: await asyncio.sleep(.12)
            response=json.dumps({"choices":[{"index":0,"message":{"role":"assistant","content":f"答复-{i}"},"finish_reason":"stop"}],"usage":{"prompt_tokens":3,"completion_tokens":2,"total_tokens":5}},ensure_ascii=False,separators=(",",":")).encode()
            head=f"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {len(response)}\r\nConnection: close\r\n\r\n".encode()
            split=response.index("答".encode())
            chunks=(head[:19],head[19:]+response[:split+1],response[split+1:split+3],response[split+3:])
            if mode=="mixed" and i==5:chunks=chunks[:-1]  # EOF with incomplete HTTP body, no session append
            for chunk in chunks:
                writer.write(chunk);await writer.drain();await asyncio.sleep(.035)
            finished.add(i);active-=1;entered=False
        except Exception as e:errors.append((i,repr(e)))
        finally:
            if entered:active-=1
            writer.close()
            try: await writer.wait_closed()
            except (ConnectionResetError,BrokenPipeError):
                if mode not in ("panic","stop","cancel"):errors.append((i,"unexpected socket reset"))
            pending.discard(task)
    server=await asyncio.start_server(handler,"127.0.0.1",0)
    port=server.sockets[0].getsockname()[1]
    fixture=root/"tests/CompletionModel.test.wang"
    fixture.write_text((root/"tests/CompletionModel.template.wang").read_text().replace("__PORT__",str(port)).replace("__MODE__",fixture_mode).replace("__TOTAL__",str(total)).replace("__WIDTH__",str(width)))
    env=dict(os.environ,HOME=str(root.parent/"consumer-home"),GIT_ALLOW_PROTOCOL="none",CWANG="0")
    process=await asyncio.create_subprocess_exec(str(compiler),"test",str(fixture),"--wbc","--strict","-j1","--wbc-timeout-ms","10000","-v",cwd=root,env=env,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
    sampled_rss=0;sampled_threads=0;samples=0
    async def sample():
        nonlocal sampled_rss,sampled_threads,samples
        while process.returncode is None:
            try:
                raw=subprocess.run(["/bin/ps","-axo","pid=,ppid=,rss="],capture_output=True,text=True,timeout=.3).stdout
                rows=[tuple(map(int,line.split())) for line in raw.splitlines() if len(line.split())==3]
                own={process.pid}
                while True:
                    expanded=own|{pid for pid,parent,rss in rows if parent in own}
                    if expanded==own:break
                    own=expanded
                own_rows=[(pid,rss) for pid,parent,rss in rows if pid in own]
                if own_rows:
                    samples+=1;sampled_rss=max(sampled_rss,sum(rss for pid,rss in own_rows))
                    threads=0
                    for pid,rss in own_rows:
                        detail=subprocess.run(["/bin/ps","-M","-p",str(pid)],capture_output=True,text=True,timeout=.3)
                        if detail.returncode==0:threads+=max(0,len(detail.stdout.strip().splitlines())-1)
                    sampled_threads=max(sampled_threads,threads)
            except (ValueError,subprocess.TimeoutExpired):pass
            await asyncio.sleep(.05)
    sampler=asyncio.create_task(sample())
    try:
        out,err=await asyncio.wait_for(process.communicate(),18)
        await sampler
        print(out.decode(),err.decode(),sep="")
        assert process.returncode==0,(mode,out,err,errors,arrived,finished)
        assert not errors and len(arrived)==len(finished)==expected and peak==width and (early or mode in ("cancel","stop")),(mode,errors,arrived,finished,peak,early)
        print(f"{mode}: actual accepted={len(arrived)} complete={len(finished)} peak={peak} next_before_first={early} sampled_client_tree_rss_KiB={sampled_rss} sampled_thread_rows={sampled_threads} samples={samples}")
    finally:
        if process.returncode is None:process.kill();await process.wait()
        if not sampler.done():sampler.cancel()
        server.close();await server.wait_closed()
        for task in list(pending):task.cancel()
        if pending:await asyncio.gather(*list(pending),return_exceptions=True)
async def main():
    for mode in sys.argv[2:] or ["good","good32","mixed","cancel","panic","stop"]:await gate(mode)
asyncio.run(main())
