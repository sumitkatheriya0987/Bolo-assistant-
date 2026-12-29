import unittest,runpy,tkinter
from unittest.mock import patch,Mock
import live
from live import *

class LiveTests(unittest.TestCase):
    def test_natural(self):
        for s in ['Could you please open Calculator for me?', 'क्या आप मेरे लिए कैलकुलेटर खोल सकते हैं?', 'Bolo zara calculator khol do na','I need to use calculator']:
            self.assertEqual(parse(s),('open','calculator'))
        self.assertEqual(parse('Please make a note that class starts at six'),('note','class starts at six'))
    def test_controls(self):
        for s in ['Stop live.', 'live band karo','लाइव बंद करो।','stop listening']:self.assertEqual(control(s),'stop')
        for s in ['Ruko','बस','stop speaking']:self.assertEqual(control(s),'interrupt')
        self.assertIsNone(control('note stop live'))
    def test_detection(self):
        d=Detector()
        silence=bytes(960)
        for _ in range(50):self.assertIsNone(d.feed(silence))
        events=[d.feed(b'\x00\x08'*480) for _ in range(10)]+[d.feed(silence) for _ in range(24)]
        self.assertEqual(events[2],'start')
        with wave.open(io.BytesIO(events[-1])) as w:self.assertEqual(w.getframerate(),16000)
    def test_mock_device(self):
        with patch('live.mm') as dev:
            for name in ('waveInOpen','waveInPrepareHeader','waveInAddBuffer','waveInStart'):
                getattr(dev,name).return_value=0
            stop=threading.Event()
            stop.set()
            self.assertEqual(list(capture(stop)),[])
            dev.waveInClose.assert_called_once()
            self.assertEqual(dev.waveInUnprepareHeader.call_count,12)
    def test_interrupt(self):
        q=queue.Queue()
        session=Live(q)
        with patch('live.speak',return_value=bytes(48000)),patch('live.winsound.PlaySound') as sound:
            session.respond(0,'hi','hello')
            self.assertEqual(q.get(timeout=3)[2],'status')
            session.cancel()
            sound.assert_called_with(None,0)
            session.post(0,'reply','late')
            self.assertTrue(q.empty())
            session.close()
            self.assertFalse(session.valid(session.epoch))
    def test_stop_transcript(self):
        session=Live(queue.Queue())
        session.turns.put((0,b'fake'))
        with patch('live.transcribe',return_value='लाइव बंद करो'):
            session.process()
        self.assertEqual(session.events.get_nowait()[2],'user')
        self.assertEqual(session.events.get_nowait()[2],'stop')
    def test_mock_ai(self):
        with patch('live.api') as api_mock:
            for kind,value,expected in [('open','paint',('open','paint')),('open','evil.exe',None),('shell','dir',None)]:
                api_mock.return_value={'choices':[{'message':{'content':json.dumps(dict(kind=kind,value=value))}}]}
                self.assertEqual(conversation('could you bring up my drawing app?',[])[0],expected)
    def test_ui(self):
        root=tkinter.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        app=runpy.run_path(str(Path(__file__).with_name('bolo.pyw')))['App'](root)
        with patch.dict(os.environ,{'OPENAI_API_KEY':''}),patch.object(Live,'start') as start,patch('live.winsound.PlaySound'):
            app.toggle_live()
            start.assert_not_called()
            os.environ['OPENAI_API_KEY']='fake'
            app.toggle_live()
            start.assert_called_once()
            session=app.live
            with patch('tkinter.messagebox.askokcancel',return_value=False),patch('subprocess.Popen') as launch,patch.object(session,'respond'):
                app.handle_live(session,0,'reply',('open paint',('open','paint'),None))
                launch.assert_not_called()
                app.stop_live()
                app.handle_live(session,0,'reply',('late',('open','paint'),None))
                launch.assert_not_called()
            self.assertIsNone(app.live)
