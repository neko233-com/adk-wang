import asyncio,pathlib,sys,os,shutil,tempfile,hashlib
root=pathlib.Path(__file__).resolve().parent
compiler=pathlib.Path(os.environ.get("WANG_GATE_COMPILER") or shutil.which("wang") or "").resolve(strict=True)
if not compiler.is_file():raise SystemExit("set WANG_GATE_COMPILER to an exact Wang executable")
hasher=hashlib.sha256()
with compiler.open("rb") as stream:
    for chunk in iter(lambda:stream.read(1048576),b""):hasher.update(chunk)
digest=hasher.hexdigest()
expected=os.environ.get("WANG_GATE_EXPECTED_SHA")
if expected and digest!=expected:raise SystemExit("compiler SHA256 mismatch")
print("compiler_sha256="+digest)
async def gate(mode):
    first=asyncio.Event();refill=asyncio.Event()
    arrived=set();finished=set();errors=[];active=0;peak=0;early=False;pending=set()
    async def handler(reader,writer):
        nonlocal active,peak,early
        task=asyncio.current_task();pending.add(task);entered=False;i=None
        try:
            data=await asyncio.wait_for(reader.readexactly(1),3);i=data[0]-65
            assert 0<=i<10 and i not in arrived
            active+=1;entered=True;peak=max(peak,active);arrived.add(i)
            if len(arrived)==8:first.set()
            if i==8:
                assert 0 not in finished;early=True;refill.set()
            await asyncio.wait_for(first.wait(),3)
            if i!=7:await asyncio.wait_for(refill.wait(),3)
            if i==0:await asyncio.sleep(.12)
            data=bytes((j+i)%256 for j in range(8193))
            if mode=="mixed" and i==5:data=data[:4096]
            for j in range(0,len(data),2048):
                writer.write(data[j:j+2048]);await writer.drain();await asyncio.sleep(.045)
            finished.add(i);active-=1;entered=False
        except Exception as e:errors.append((i,repr(e)))
        finally:
            if entered:active-=1
            writer.close();await writer.wait_closed();pending.discard(task)
    server=await asyncio.start_server(handler,"127.0.0.1",0)
    port=server.sockets[0].getsockname()[1]
    scratch=tempfile.TemporaryDirectory(prefix="adk-held-bytes-probe-");fixture=pathlib.Path(scratch.name)/"HeldBytes.test.wang";fixture.write_text((root/"HeldBytes.template.wang").read_text().replace("__PORT__",str(port)).replace("__MODE__",mode))
    process=await asyncio.create_subprocess_exec(str(compiler),"test",str(fixture),"--wbc","--strict","-j1","--wbc-timeout-ms","9000","-v",stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE,env=dict(os.environ,CWANG="0"))
    try:
        out,err=await asyncio.wait_for(process.communicate(),14)
        print(out.decode(),err.decode(),sep="")
        assert process.returncode==0,(mode,out,err,errors,arrived,finished)
        assert not errors and len(arrived)==len(finished)==10 and peak==8 and early,(mode,errors,arrived,finished,peak,early)
        print(f"{mode}: accepted={len(arrived)} completed={len(finished)} peer_peak={peak} ninth_before_first={early}")
    finally:
        if process.returncode is None:process.kill();await process.wait()
        server.close();await server.wait_closed()
        for task in list(pending):task.cancel()
        if pending:await asyncio.gather(*list(pending),return_exceptions=True)
        scratch.cleanup()
async def main():
    for mode in sys.argv[1:] or ["good","mixed"]:await gate(mode)
asyncio.run(main())
