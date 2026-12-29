import asyncio,pathlib,time,sys,os,shutil,tempfile,hashlib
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

async def gate(mode):
    arrivals=[];errors=[];first_response=None;pending=set()
    async def handler(reader,writer):
        nonlocal first_response
        task=asyncio.current_task();pending.add(task)
        try:
            raw=await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"),2)
            assert raw.startswith(b"POST /retry HTTP/1.1\r\n")
            assert b"Content-Length: 1\r\n" in raw and await reader.readexactly(1)==b"X"
            index=len(arrivals);arrivals.append(time.monotonic())
            if index==0:
                if mode=="unknown":return
                first_response=time.monotonic()
                writer.write(b"HTTP/1.1 429 Too Many Requests\r\nRetry-After: 1\r\nContent-Length: 0\r\n\r\n")
                await writer.drain()
            else:
                assert mode=="retry" and index==1,("unexpected replay",mode,index)
                assert first_response is not None and arrivals[-1]-first_response>=.95,("retry shortened",arrivals[-1]-first_response)
                writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 1\r\n\r\nY");await writer.drain()
        except Exception as e:errors.append(repr(e))
        finally:
            writer.close();await writer.wait_closed();pending.discard(task)
    server=await asyncio.start_server(handler,"127.0.0.1",0)
    port=server.sockets[0].getsockname()[1]
    scratch=tempfile.TemporaryDirectory(prefix="adk-retry-probe-");fixture=pathlib.Path(scratch.name)/"RetryCoordinator.test.wang"
    fixture.write_text((root/"RetryCoordinator.template.wang").read_text().replace("__PORT__",str(port)).replace("__MODE__",mode))
    process=await asyncio.create_subprocess_exec(str(compiler),"test",str(fixture),"--wbc","--strict","-j1","--wbc-timeout-ms","8000",stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE,env=dict(os.environ,CWANG="0"))
    try:
        out,err=await asyncio.wait_for(process.communicate(),12)
        print(out.decode(),err.decode(),sep="")
        assert process.returncode==0,(mode,out,err,errors)
        await asyncio.sleep(1.05 if mode=="cancel" else .12)
        assert not errors and len(arrivals)==(2 if mode=="retry" else 1),(mode,arrivals,errors)
        gap=arrivals[1]-first_response if len(arrivals)==2 else None
        print(f"{mode}: actual POST sends={len(arrivals)} known429_retry_gap_s={gap}")
    finally:
        if process.returncode is None:process.kill();await process.wait()
        server.close();await server.wait_closed()
        for task in list(pending):task.cancel()
        if pending:await asyncio.gather(*list(pending),return_exceptions=True)
        scratch.cleanup()
async def main():
    for mode in sys.argv[1:] or ["retry","cancel","unknown"]:await gate(mode)
asyncio.run(main())
