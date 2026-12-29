import unittest,runpy,tkinter
from unittest.mock import patch,Mock
from pathlib import Path
import screen_local as sc

class ScreenTests(unittest.TestCase):
    def test_commands(self):
        for s,op in [('window chuno','pick'),('स्क्रीन दिखाओ','inspect'),('screen padho','inspect'),('click Next','click'),('अगला दबाओ','click'),('upar scroll karo','up'),('नीचे स्क्रॉल करो','down'),('फील्ड में लिखो नमस्ते','type'),('field mein likho Hello','type')]:
            self.assertEqual(sc.request(s)[0],op)
        self.assertEqual(sc.request('click send')[0],'help')
        self.assertIsNone(sc.request('open calculator'))
    def test_cancel_and_recheck(self):
        a=Mock(live=None,recording=False,busy=False)
        a.offline.active=None
        screen=sc.Screen(a)
        screen.window=dict(title='Practice',pid=1)
        rows=[dict(name='Notes',writable=True,id='test',sample='')]
        with patch('screen_local.call',return_value=rows) as call,patch('tkinter.messagebox.askokcancel',return_value=False) as confirm:
            self.assertEqual(screen.run('type','hello'),'Cancelled.')
            self.assertEqual(call.call_count,1)
            self.assertIn('hello',confirm.call_args.args[1])
            confirm.return_value=True
            call.side_effect=[rows,OSError()]
            self.assertIn('changed',screen.run('type','hello'))
            self.assertIsNone(screen.window)
    def test_local_only(self):
        root=tkinter.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        app=runpy.run_path(str(Path(__file__).with_name('bolo.pyw')))['App'](root)
        app.cloud.set(True)
        app.screen.window=dict(title='Test',pid=1)
        with patch.object(app,'background') as cloud,patch('screen_local.call') as bridge,patch('tkinter.messagebox.askokcancel',return_value=False):
            app.fill('read screen')
            app.send()
            app.offline.finish('स्क्रीन पढ़ो')
            app.fill('unsupported command')
            app.send()
            cloud.assert_not_called()
            bridge.assert_not_called()
            app.fill('disconnect window')
            app.send()
            self.assertIsNone(app.screen.window)
    def test_polite_screen(self):
        for phrase,expected in [('Could you please read the screen?',('inspect','')),('स्क्रीन पढ़कर दिखाओ',('inspect','')),('scroll down please',('down','')),('ऊपर स्क्रॉल करें',('up','')),('neeche scroll kar do',('down','')),('type into the empty field Hello please',('type','Hello please'))]:
            self.assertEqual(sc.request(phrase),expected)
    def test_preview_priority(self):
        a=Mock(live=None,recording=False,busy=False)
        a.offline.active=None
        screen=sc.Screen(a)
        screen.window=dict(title='Test',pid=12)
        rows=[dict(kind='Button',name='Button',sample='',writable=False)]*36+[dict(kind='Field',name='Editor',sample='Example',editor=True,writable=False)]
        with patch('screen_local.call',return_value=rows) as invoke,patch('tkinter.messagebox.askokcancel',return_value=True) as ask:
            self.assertIn('Example',screen.run('inspect',''))
            self.assertIn('not overwrite',screen.run('type','new'))
            self.assertEqual(invoke.call_count,2)
            ask.assert_called_once()
    def test_speech_separators(self):
        for phrase,expected in [('Bolo, read my screen.',('inspect','')),('Please, scroll down.',('down','')),('बोलो, स्क्रीन पढ़ो।',('inspect','')),('Screen, padho.',('inspect','')),('नीचे स्क्रॉल करो ना।',('down','')),('Click on Next.',('click','Next')),('Please click the Previous button.',('click','Previous')),('Screen type: Hello, Ravi!',('type','Hello, Ravi!')),('फील्ड में लिखो: नमस्ते।',('type','नमस्ते।')),('Could you scroll up, please?',('up','')),('screen type Hello, please!',('type','Hello, please!')),('field mein likho, A  B!',('type','A  B!'))]:
            self.assertEqual(sc.request(phrase),expected,phrase)
        for phrase in ['click on Send','click Next, delete files','screen type:', 'scroll down, then click Next']:
            self.assertEqual(sc.request(phrase),('help',''))
    def test_reject_before_inspection(self):
        a=Mock(live=None,recording=False,busy=False)
        a.offline.active=None
        screen=sc.Screen(a)
        screen.window=dict(title='Test',pid=12,hwnd=77)
        with patch('screen_local.call') as bridge:
            for v in ('','  ','passcode sample','password','a'*401,'text\nmore'):
                self.assertIn('non-sensitive',screen.run('type',v))
            bridge.assert_not_called()
    def test_exact_handle_confirmation(self):
        a=Mock(live=None,recording=False,busy=False)
        a.offline.active=None
        screen=sc.Screen(a)
        screen.window=dict(title='Test',pid=12,hwnd=77,stamp=55)
        with patch('screen_local.call',side_effect=[[dict(name='Notes',id='A',editor=True,sample='')],True]) as bridge,patch('tkinter.messagebox.askokcancel',return_value=True) as confirm:
            screen.run(*sc.request('Could you scroll down, please?'))
            self.assertIn('12 / 77',confirm.call_args.args[1])
            self.assertEqual(bridge.call_args.kwargs,dict(title='Test',pid=12,hwnd=77,stamp=55,op='down',id='A',arg='Notes',before='',input=''))
