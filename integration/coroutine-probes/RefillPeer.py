import asyncio,pathlib,sys,os,shutil,tempfile,hashlib
root=pathlib.Path(__file__).resolve().parent
compiler=pathlib.Path(os.environ.get("WANG_GATE_COMPILER") or shutil.which("wang") or "").resolve(strict=True)
if not compiler.is_file(): raise SystemExit("set WANG_GATE_COMPILER to an exact Wang executable")
hasher=hashlib.sha256()
with compiler.open("rb") as stream:
    for chunk in iter(lambda:stream.read(1048576),b""):hasher.update(chunk)
digest=hasher.hexdigest()
expected=os.environ.get("WANG_GATE_EXPECTED_SHA")
if expected and digest!=expected: raise SystemExit("compiler SHA256 mismatch")
print("compiler_sha256="+digest)

async def main():
    first=asyncio.Event();refill=asyncio.Event()
    arrived=set();completed=set();errors=[];active=0;peak=0;early=False
    pending=set()
    async def handler(reader,writer):
        nonlocal active,peak,early
        task=asyncio.current_task();pending.add(task);index=None;entered=False
        try:
            head=await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"),3)
            method,path,version=head.split(b"\r\n")[0].split()
            i=int(path.rsplit(b"/",1)[1]);index=i
            assert method==b"POST" and version==b"HTTP/1.1" and path==f"/job/{i}".encode()
            assert i<10 and i not in arrived and await reader.readexactly(1)==bytes((65+i,))
            assert b"Content-Length: 1\r\n" in head
            active+=1;entered=True;peak=max(peak,active);arrived.add(i)
            if len(arrived)==8:first.set()
            if i==8:
                assert 0 not in completed,"slow first completed before refill"
                early=True;refill.set()
            await asyncio.wait_for(first.wait(),3)
            if i!=7: await asyncio.wait_for(refill.wait(),3)
            if i==0:await asyncio.sleep(.12)
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 1\r\n\r\n"+bytes((65+i,)))
            await writer.drain()
            completed.add(i);active-=1;entered=False
        except Exception as e:errors.append((index,repr(e)))
        finally:
            if entered: active-=1
            writer.close()
            await writer.wait_closed()
            pending.discard(task)
    server=await asyncio.start_server(handler,"127.0.0.1",0)
    port=server.sockets[0].getsockname()[1]
    scratch=tempfile.TemporaryDirectory(prefix="adk-refill-probe-");fixture=pathlib.Path(scratch.name)/"Refill.test.wang";fixture.write_text((root/"Refill.template.wang").read_text().replace("__PORT__",str(port)))
    process=await asyncio.create_subprocess_exec(str(compiler),"test",str(fixture),"--wbc","--strict","-j1","--wbc-timeout-ms","9000",stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE,env=dict(os.environ,CWANG="0"))
    try:
        out,err=await asyncio.wait_for(process.communicate(),14)
        print(out.decode(),err.decode(),sep="")
        assert process.returncode==0,(out,err,errors,arrived,completed)
        assert not errors and len(arrived)==len(completed)==10 and peak==8 and early,(errors,arrived,completed,peak,early)
        print(f"actual accepted={len(arrived)} completed={len(completed)} peer_peak={peak} ninth_before_slow_first={early}")
    finally:
        if process.returncode is None:process.kill();await process.wait()
        server.close();await server.wait_closed()
        for task in list(pending): task.cancel()
        if pending:await asyncio.gather(*list(pending),return_exceptions=True)
        scratch.cleanup()
asyncio.run(main())
