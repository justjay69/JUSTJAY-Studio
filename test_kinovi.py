"""Offline tests. No paid or live API calls."""
import tempfile, unittest, json
from pathlib import Path
from unittest.mock import patch
from kinovi import Kinovi, build_inputs

class Tests(unittest.TestCase):
    def test_pagination(self):
        a=Kinovi('test'); pages=[{'models':[{'modelId':'magi2','mediaType':'video'},{'modelId':'minimax-h3','mediaType':'video'}],'total':3},{'models':[{'modelId':'music','mediaType':'audio'}],'total':3}]
        with patch.object(a,'call',side_effect=pages) as m:
            self.assertEqual([x['id'] for x in a.catalog()],['magi2','minimax-h3','music']);self.assertEqual(m.call_args_list[1].kwargs['offset'],2)
    def test_rpc_json_and_sse(self):
        from unittest.mock import MagicMock
        def response(*args,**kwargs):
            r=MagicMock();r.__enter__.return_value=r;r.status_code=200;r.headers={'Content-Type':'text/event-stream'};r.text='data: '+json.dumps({'jsonrpc':'2.0','id':kwargs['json']['id'],'result':{'content':[{'type':'text','text':'{"credits":2.17}'}]}})+'\n\n';return r
        with patch('kinovi.requests.post',side_effect=response):self.assertEqual(Kinovi('test').estimate('example',{}),2.17)
    def test_cap(self):
        a=Kinovi('test')
        with patch.object(a,'call',return_value={'taskId':'test'}) as m:
            a.submit('m',{'prompt':'hello'},3);m.assert_called_once_with('create_task',modelId='m',inputs={'prompt':'hello'},maxCredits=3)
            with self.assertRaises(ValueError):a.submit('m',{},2.17)
    def test_mapping(self):
        schema={'type':'object','properties':{'prompt':{'type':'string'},'imageUrls':{'type':'array','items':{'type':'string'},'maxItems':1},'duration':{'type':'integer','minimum':4,'maximum':15}},'required':['prompt','duration'],'additionalProperties':False}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.png';p.write_bytes(b'test');refs=[('Image','Reference',p)];calls=[]
            def upload(path):calls.append(path);return 'https://static.example/a.png'
            body=build_inputs(schema,{'duration':12,'imageUrls':[]},'test',refs,upload);self.assertEqual(body['imageUrls'],['https://static.example/a.png']);self.assertEqual(calls,[p])
            with self.assertRaises(ValueError):build_inputs(schema,{'duration':12},'test',refs*2,upload)
            with self.assertRaises(ValueError):build_inputs(schema,{'duration':12},'test',[('Video','Reference',p)],upload)
            self.assertEqual(calls,[p])
    def test_repeated_pagination(self):
        a=Kinovi('test')
        with patch.object(a,'call',return_value={'models':[{'id':'same'}]}):
            with self.assertRaises(RuntimeError):a.catalog()
if __name__=='__main__':unittest.main(verbosity=2)
