"""Offline checks for Kinovi comparison rates and submission guards."""
import sys,unittest
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import kinovi,picker
from kinovi_ui import KinoviUI

def row(mid,unit,amount):
    return f'<tr><td><span>Label</span><span>{mid}</span></td><td>Maker</td><td>Unit<span>per {unit}</span></td><td>From<span>{amount}</span></td></tr>'

class Rates(unittest.TestCase):
    def test_public(self):
        page=row('m-edit','image','$0.09')+row('m-text-to-image','image','$0.01')+row('x','run','—')+row('y','1k tokens','$0.002')
        with patch.object(kinovi.requests,'get') as get:
            response=get.return_value.__enter__.return_value
            response.status_code=200
            response.iter_content.return_value=[page[:50].encode(),page[50:].encode()]
            rates=kinovi.public_rates()
            self.assertEqual(get.call_args.kwargs['headers'],{'Accept-Language':'en'})
        models=kinovi.attach_public_rates([dict(id=i) for i in ('m','m-edit','x','y')],rates)
        data=[picker.price_info(None,'kinovi',m,None) for m in models]
        self.assertEqual([v[0] for v in data],['From $0.01/image','From $0.09/image','Live quote','From $0.002/1k tokens'])
        self.assertIn('m-text-to-image',str(data[0][1]))
        self.assertEqual(data[1][2],('USD','image',0.09))
        self.assertIsNone(data[2][2])
    def test_fallback(self):
        with patch.object(kinovi.requests,'get',side_effect=kinovi.requests.Timeout):
            self.assertEqual(kinovi.public_rates(),{})
        table=kinovi._RateTable()
        table.feed(row('a','image','$1')+row('a','image','$2')+row('b','run','$0'))
        self.assertEqual(table.rates,{})
    def test_no_quote_no_submission(self):
        o=Mock(active_job=None,kinovi_quote=None,current={'id':'m','_public_rate':(1,'image','m')})
        KinoviUI.kinovi_generate(o)
        o.task.assert_not_called()
if __name__=='__main__':unittest.main()
