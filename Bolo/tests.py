import unittest, tempfile, runpy
from unittest.mock import patch
from actions import *

class Tests(unittest.TestCase):
    def test_commands(self):
        for text,expected in [
            ('Calculator kholo',('open','calculator')),('Notepad खोलो',('open','notepad')),
            ('open settings',('open','settings')),('समय बताओ',('time','')),
            ('YouTube par yoga',('video','yoga')),('search for time zones',('search','time zones')),
            ('Google par Jaipur weather search karo',('search','Jaipur weather')),
            ('कॉपी नमस्ते',('copy','नमस्ते')),('Note: Call Ravi',('note','Call Ravi'))]:
            self.assertEqual(parse(text),expected)
    def test_deny(self):
        for s in ['delete files','open cmd','restart','paint & calc','फाइल हटाओ','open evil.exe','open https://example.org']:
            self.assertFalse(checked(*(parse(s) or (None,None))))
        for x in [('open','cmd.exe'),('shell','dir'),('open','../paint'),('search',None)]:
            self.assertRaises(ValueError,perform,*x,None,None)
    def test_notes(self):
        with tempfile.TemporaryDirectory() as d:
            for i in range(2):perform('note','नमस्ते',None,Path(d))
            self.assertEqual([p.read_text(encoding='utf8') for p in Path(d).glob('Notes/*.txt')],['नमस्ते']*2)
    def test_dispatch(self):
        with patch('os.startfile') as f,patch('subprocess.Popen') as p,patch('actions.chrome_path',return_value=Path('chrome.exe')):
            for name in APPS:
                if name not in ('downloads','documents'):perform('open',name,None,None)
            self.assertEqual(p.call_count,5)
            self.assertEqual(f.call_count,3)
            perform('search','a #b',None,None)
            f.assert_called_with('https://www.google.com/search?q=a+%23b')
    def test_gui(self):
        import tkinter
        app=runpy.run_path(str(Path(__file__).with_name('bolo.pyw')))['App']
        root=tkinter.Tk()
        root.withdraw()
        try:
            ui=app(root)
            ui.fill('समय बताओ')
            ui.send()
            root.update()
            self.assertRegex(ui.log.get('1.0','end'),r'\d\d:\d\d')
        finally:root.destroy()

class ChromeTests(unittest.TestCase):
    def test_launch_without_search(self):
        with patch('actions.chrome_path',return_value=Path('chrome.exe')),patch('subprocess.Popen') as launch,patch('os.startfile') as browser:
            for cmd in ['Open Google Chrome','Chrome kholo','Google Chrome kholo','क्रोम खोलो','गूगल क्रोम खोल दीजिए','Chrome open kar do']:
                self.assertEqual(parse(cmd),('open','chrome'))
                perform(*parse(cmd),None,None)
                launch.assert_called_once_with(['chrome.exe'],shell=False)
                launch.reset_mock()
            browser.assert_not_called()
            for cmd in ['Chrome --help','Google Chrome --incognito','Chrome kholo aur paint kholo','Chrome & calc']:
                self.assertNotEqual(parse(cmd),('open','chrome'))
        with patch('actions.chrome_path',return_value=None),patch('subprocess.Popen') as launch:
            self.assertIn('not found',perform('open','chrome',None,None))
            launch.assert_not_called()

    def test_polite_requests(self):
        for s in ['Chrome pe cats search kar do','Google Chrome pe cats search kijiye','Chrome mein please search for cats','Could you please search for cats on Google Chrome?']:
            self.assertEqual(parse(s),('chrome','cats'))
        self.assertEqual(parse('Chrome pe search kar do'),('topic',''))
        self.assertEqual(parse('note Chrome kholo'),('note','Chrome kholo'))
        for s in ['Open my Downloads folder','डाउनलोड फोल्डर खोलो','Downloads folder ko open kar do']:
            self.assertEqual(parse(s),('open','downloads'))
        self.assertEqual(parse('Downloads mein Trip video chala do'),('download','video:Trip'))
        self.assertEqual(parse('डाउनलोड से छुट्टी वीडियो चला दो'),('download','video:छुट्टी'))

    def test_chrome(self):
        cases=[
            ('क्रोम पर जाकर दिल्ली का मौसम सर्च करो','दिल्ली का मौसम'),
            ('Chrome pe jaake cats search karo','cats'),
            ('open Chrome and search for cats','cats'),
            ('Please search for C++ #1 in Chrome','C++ #1'),
            ('Chrome par jaakar "red fox" search karo','"red fox"'),
            ('Chrome pe --help search karo','--help')]
        with patch('actions.chrome_path',return_value=Path('chrome.exe')),patch('subprocess.Popen') as run,patch('os.startfile') as default:
            for command,topic in cases:
                result=parse(command)
                self.assertEqual(result,('chrome',topic))
                perform(*result,None,None)
                run.assert_called_with(['chrome.exe','https://www.google.com/search?q='+urllib.parse.quote_plus(topic)],shell=False)
            default.assert_not_called()
    def test_missing_browser(self):
        with patch('actions.chrome_path',return_value=None),patch('subprocess.Popen') as run,patch('os.startfile') as default:
            self.assertIn('not found',perform('chrome','cats',None,None))
            run.assert_not_called()
            default.assert_not_called()
    def test_guards(self):
        for s in ['Chrome pe search karo','क्रोम पर जाकर सर्च करो','open Chrome and search for']:
            self.assertEqual(parse(s),('topic',''))
        for s in ['open Chrome and search for cats & calc','Chrome pe delete files search karo','open Chrome and search for cats and open paint']:
            self.assertEqual(parse(s),('blocked',''))
        self.assertIsNone(checked('chrome',''))
        self.assertEqual(parse('search for cats'),('search','cats'))
        self.assertEqual(parse('copy Chrome pe cats search karo'),('copy','Chrome pe cats search karo'))
    def test_typed_chat(self):
        import tkinter
        root=tkinter.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        with patch.dict(os.environ,{'OPENAI_API_KEY':''}),patch('actions.chrome_path',return_value=Path('chrome.exe')),patch('subprocess.Popen') as launch,patch('tkinter.messagebox.askokcancel',return_value=False) as confirm:
            ui=runpy.run_path(str(Path(__file__).with_name('bolo.pyw')))['App'](root)
            ui.fill('Chrome pe search karo')
            ui.send()
            self.assertIn('What should I search',ui.log.get('1.0','end'))
            confirm.assert_not_called()
            ui.fill('Chrome pe jaake cats search karo')
            ui.send()
            confirm.assert_called_once()
            launch.assert_not_called()
            confirm.return_value=True
            ui.fill('open Chrome and search for cats')
            ui.send()
            launch.assert_called_once_with(['chrome.exe','https://www.google.com/search?q=cats'],shell=False)


from test_downloads import DownloadsTests
from test_screen import ScreenTests
from test_offline import OfflineTests
from test_contacts import ContactTests
from test_extras import ExtraTests
from test_live import LiveTests
if __name__=='__main__':unittest.main(verbosity=2)







