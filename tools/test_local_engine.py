"""Optional real yt-dlp integration. Only fetches a local generated test clip."""
from pathlib import Path
from unittest.mock import patch
from threading import Event,Thread
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import tempfile,functools,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import export_media as engine,continuation

if len(sys.argv)>1:engine.LOCAL_ROOT=Path(sys.argv[1]).resolve()
if not engine.local_command():raise SystemExit('Install yt-dlp from Downloader first.')
stop=Event()
def report(*args):pass
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    continuation.run(['-f','lavfi','-i','color=s=128x96:d=1','-f','lavfi','-i',
                      'sine=duration=1','-c:v','libx264','-c:a','aac',str(root/'clip.mp4')])
    with ThreadingHTTPServer(('127.0.0.1',0),functools.partial(SimpleHTTPRequestHandler,directory=tmp)) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        url=f'http://127.0.0.1:{server.server_port}/clip.mp4'
        try:
            try:engine.local_args(url)
            except engine.DownloadError:pass
            else:raise AssertionError('Loopback must be refused in production')
            # Only the test subprocess may request the loopback fixture.
            original=engine.local_args
            def fixture(source):
                assert source==url
                with patch.object(engine.socket,'getaddrinfo',return_value=[(0,0,0,0,('8.8.8.8',443))]):
                    return original('https://example.org/clip.mp4')
            with patch.object(engine,'local_args',fixture):
                for fmt in ('best','mp3','wav','flac','m4a'):
                    path=engine.local_download(url,fmt,root,stop,report)
                    duration,video,audio=continuation.probe(path)
                    assert duration>0 and video==(fmt=='best') and audio,(fmt,path)
                assert not list(root.glob('.local-*'))
                info=root/'info.json'
                info.write_text(json.dumps(dict(id='demo',title='Demo',extractor='generic',webpage_url=url,
                    formats=[dict(url=url,height=720,acodec='aac',vcodec='h264',format_id='720')])))
                process=engine.local_process
                def offline(args,*other):
                    return process(args[:-2]+['--load-info-json',str(info)],*other)
                with patch.object(engine,'local_process',offline):
                    assert engine.local_options(url,stop,report)==([720],True)
        finally:server.shutdown()
print('Local engine checks passed')
