import unittest, tempfile,runpy,tkinter
from unittest.mock import patch
from actions import *
from live import Live
import queue

class ContactTests(unittest.TestCase):
    def test_import(self):
        data='BEGIN:VCARD\r\nVERSION:3.0\r\nFN:Rahul Sha\r\n rma\r\nitem1.TEL;TYPE=CELL:+1 (202) 555-0100\r\nEND:VCARD\r\nBEGIN:VCARD\nN:Test;Sample;;;\nTEL:2025550101\nEND:VCARD'
        self.assertEqual(contacts.cards(data),([('Rahul Sharma','12025550100')],1))
        rows,bad=contacts.cards(data,'+1')
        self.assertEqual(rows[1],('Sample Test','12025550101'))
        self.assertEqual(bad,0)
        self.assertEqual(contacts.merge(rows,rows),rows)
        with tempfile.TemporaryDirectory() as d:
            book=contacts.Book(Path(d)/'mock.json')
            book.save(rows)
            self.assertEqual(book.load(),rows)
    def test_match(self):
        rows=[('Rahul A','12025550100'),('Rahul B','12025550101'),('राहुल','12025550100')]
        self.assertEqual(len(contacts.matches(rows,'RAHUL')),2)
        self.assertEqual(contacts.matches(rows,'Rah'),[])
        self.assertEqual(contacts.matches(rows,'राहुल'),[rows[2]])
    def test_names(self):
        for s in ['WhatsApp pe Rahul ki chat kholo','Open chat with Rahul on WhatsApp','WhatsApp chat with Rahul']:
            self.assertEqual(parse(s),('contact',('Rahul','')))
        self.assertEqual(parse('व्हाट्सएप पर राहुल की चैट खोलो'),('contact',('राहुल','')))
        self.assertEqual(parse('WhatsApp pe Rahul ko message Hi!'),('contact',('Rahul','Hi!')))
        self.assertEqual(parse('select WhatsApp contact'),('contact_ask',''))
        self.assertEqual(contacts.request('cancel',True),('contact_cancel',''))
        self.assertIsNone(contacts.request('Rahul'))
    def test_chat(self):
        r=tkinter.Tk()
        r.withdraw()
        self.addCleanup(r.destroy)
        ui=runpy.run_path(str(Path(__file__).with_name('bolo.pyw')))['App'](r)
        ui.cloud.set(True)
        def send(s):
            ui.fill(s)
            ui.send()
        with patch.object(ui.book,'load',return_value=[('Rahul Sharma','12025550100')]) as load,patch.object(ui,'background') as cloud,patch('os.startfile') as launch,patch('tkinter.messagebox.askokcancel',return_value=True) as confirm:
            send('Select WhatsApp contact')
            send('Rahul')
            launch.assert_called_once_with('https://wa.me/12025550100')
            send('WhatsApp pe Rahul ko message Hi!')
            launch.assert_called_with('https://wa.me/12025550100?text=Hi%21')
            launch.reset_mock()
            send('WhatsApp pe Rohan ki chat kholo')
            self.assertTrue(ui.pending)
            send('cancel')
            self.assertFalse(ui.pending)
            confirm.return_value=False
            send('WhatsApp pe Rahul ki chat kholo')
            load.return_value.append(('Rahul Kumar','12025550101'))
            with patch('contacts.pick',return_value=None) as choose:
                send('WhatsApp pe Rahul ki chat kholo')
                choose.assert_called_once()
            launch.assert_not_called()
            cloud.assert_not_called()
    def test_live_name(self):
        q=queue.Queue()
        session=Live(q)
        session.pending=True
        session.turns.put((0,b'fake'))
        def post(t,k,*args):
            if k=='reply':
                q.put(args)
                session.stop.set()
        with patch('live.transcribe',return_value='Rahul'),patch.object(session,'post',side_effect=post),patch('live.conversation') as ai:
            session.process()
            ai.assert_not_called()
            self.assertEqual(q.get_nowait()[1],('contact',('Rahul','')))
