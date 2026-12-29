import unittest,tempfile,runpy,tkinter
from unittest.mock import patch
from actions import *

class DownloadsTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.home=Path(d.name).resolve()
        self.root=self.home/'Downloads'
        self.root.mkdir()
        for item in ['Project_Report.pdf','Trip.mp4','Trip.docx','Trip.exe','cats.lnk','bad.pdf.exe','गणित.pdf','movie.mkv','notes.txt','file.url']:
            (self.root/item).touch()
        (self.root/'folder.pdf').mkdir()
        (self.root/'folder.pdf'/'nested.pdf').touch()
        for target,value in [('pathlib.Path.home',self.home),('os.startfile',None)]:
            p=patch(target,return_value=value)
            self.addCleanup(p.stop)
            self.launch=p.start()
    def test_names(self):
        for s,name in [('Open Project Report from Downloads','Project_Report.pdf'),('Downloads mein Trip video chalao','Trip.mp4'),('डाउनलोड में गणित पीडीएफ खोलो','गणित.pdf'),('open the document called Trip in Downloads','Trip.docx'),('play movie from downloads','movie.mkv'),('Downloads se notes.txt kholo','notes.txt')]:
            result=parse(s)
            self.assertEqual(result[0],'download')
            perform(*result,None,None)
            self.launch.assert_called_with(str(self.root/name),'open')
        self.assertEqual(parse('open Downloads'),('open','downloads'))
        self.assertEqual(parse('create folder Test in Downloads'),('folder','downloads:Test'))
    def test_missing_or_multiple(self):
        for s in ['trip','missing','cats','file','folder','nested','mov']:
            self.assertNotEqual(len(downloads.find('file:'+s)),1)
            perform('download','file:'+s,None,None)
        self.launch.assert_not_called()
    def test_escape(self):
        for name in ['../Trip','..\\Trip','C:secret','Trip.exe','cats.lnk','file.url','report.docm','..','bad.pdf.exe','x.pdf:ads','a\x00b','*.pdf','\\\\server\\foo','CON.txt']:
            self.assertIsNone(checked('download','file:'+name))
            self.assertRaises(ValueError,perform,'download','file:'+name,None,None)
        (self.home/'outside.pdf').touch()
        os.link(self.home/'outside.pdf',self.root/'alias.pdf')
        self.assertFalse(downloads.find('file:alias.pdf'))
        with patch.object(Path,'resolve',return_value=self.home/'different'):
            self.assertRaises(OSError,downloads.find,'file:notes.txt')
        self.launch.assert_not_called()
    def test_chat_and_voice(self):
        r=tkinter.Tk()
        r.withdraw()
        self.addCleanup(r.destroy)
        ui=runpy.run_path(str(Path(__file__).with_name('bolo.pyw')))['App'](r)
        with patch('tkinter.messagebox.askokcancel',return_value=False) as confirm:
            ui.fill('open Trip from downloads')
            ui.send()
            self.launch.assert_not_called()
            self.assertIn('Trip.mp4',ui.log.get('1.0','end'))
            ui.fill('open Trip.mp4 from downloads')
            ui.send()
            confirm.assert_not_called()
            self.launch.assert_called_once_with(str(self.root/'Trip.mp4'),'open')
            self.launch.reset_mock()
            ui.offline.finish('Downloads mein Trip video chalao')
            confirm.assert_called_once()
            self.launch.assert_not_called()
            confirm.return_value=True
            ui.execute(parse('open trip.docx from downloads'),True)
            self.launch.assert_called_once_with(str(self.root/'Trip.docx'),'open')
