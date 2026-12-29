import unittest,tempfile,runpy,tkinter
from unittest.mock import patch
from actions import *

class ExtraTests(unittest.TestCase):
    def test_languages(self):
        for s in ['कैमरा ओपन करो और फाइल एक्सप्लोरर ओपन करो','open Camera and File Explorer','camera kholo aur file explorer kholo']:
            self.assertEqual(parse(s),('pair',''))
        for s in ['open camera','कैमरा खोलो','camera open karo']:
            self.assertEqual(parse(s),('camera',''))
        for s in ['file explorer open karo','फाइल एक्सप्लोरर ओपन करो','open Explorer']:
            self.assertEqual(parse(s),('open','explorer'))
        for s in ['open Camera and delete files','camera aur cmd','camera और paint','open camera and file explorer and settings']:
            self.assertNotEqual(parse(s),('pair',''))
    def test_launch(self):
        with patch('os.startfile') as launch,patch('subprocess.Popen') as exe:
            perform('pair','',None,None)
            launch.assert_called_once_with('microsoft.windows.camera:')
            exe.assert_called_once_with([str(Path(os.environ['SystemRoot'])/'explorer.exe')],shell=False)
            perform(*parse('WhatsApp kholo'),None,None)
            launch.assert_called_with('https://web.whatsapp.com/')
    def test_folder(self):
        self.assertEqual(parse('डेस्कटॉप पर काम नाम का फोल्डर बनाओ'),('folder','desktop:काम'))
        self.assertEqual(parse('Documents mein Maths folder banao'),('folder','documents:Maths'))
        with tempfile.TemporaryDirectory() as d,patch('extras.folder_path',return_value=Path(d)):
            r=parse('create a folder called My Work in Downloads')
            self.assertEqual(r,('folder','downloads:My Work'))
            perform(*r,None,None)
            self.assertTrue((Path(d)/'My Work').is_dir())
            self.assertIn('already exists',perform(*r,None,None))
        for value in ['desktop:../test','documents:con.txt','downloads:..','desktop:C:/test','desktop:x\\y','desktop:x.','temp:bad','downloads:foo:bar','desktop:COM1']:
            self.assertIsNone(checked('folder',value))
    def test_drafts(self):
        with patch('os.startfile') as launch:
            for s in ['WhatsApp +1 202 555 0100: नमस्ते','व्हाट्सएप पर +12025550100 को मैसेज नमस्ते','WhatsApp pe 12025550100 ko message नमस्ते']:
                self.assertEqual(parse(s),('draft','12025550100:नमस्ते'))
                perform(*parse(s),None,None)
                launch.assert_called_with('https://wa.me/12025550100?text='+urllib.parse.quote('नमस्ते'))
            perform(*parse('WhatsApp choose: Hi #1? + yes!'),None,None)
            launch.assert_called_with('https://wa.me/?text=Hi%20%231%3F%20%2B%20yes%21')
        for s in ['WhatsApp +123: Hello','WhatsApp +12025550100','WhatsApp Ravi: hello','WhatsApp choose:']:
            self.assertEqual(parse(s),('draft_help',''))
        self.assertIsNone(checked('draft','someone:Hi'))
        self.assertIsNone(checked('draft','choose:hi\nthere'))
    def test_confirm(self):
        root=tkinter.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        ui=runpy.run_path(str(Path(__file__).with_name('bolo.pyw')))['App'](root)
        with patch('tkinter.messagebox.askokcancel',return_value=False) as ask,patch('extras.perform_extra') as execute:
            for text in ['camera kholo','create folder Homework in Documents','WhatsApp +12025550100: Hello']:
                ui.fill(text)
                ui.send()
            self.assertEqual(ask.call_count,3)
            self.assertIn('+12025550100',ask.call_args.args[1])
            self.assertIn('Hello',ask.call_args.args[1])
            execute.assert_not_called()
