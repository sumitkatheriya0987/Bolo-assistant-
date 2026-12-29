import unittest,runpy,tkinter,threading
from pathlib import Path
from unittest.mock import patch,Mock
import offline

class OfflineTests(unittest.TestCase):
    def setUp(self):
        root=tkinter.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        self.a=runpy.run_path(str(Path(__file__).with_name('bolo.pyw')))['App'](root)
        self.o=self.a.offline

    def test_no_cloud(self):
        self.a.cloud.set(True)
        with patch.object(self.a,'background') as cloud,patch.object(self.a,'execute') as execute:
            execute.return_value='ok'
            self.o.finish('open calculator')
            execute.assert_called_once_with(('open','calculator'),True)
            self.o.finish('what is the capital of mars')
            self.o.finish('delete files')
            execute.assert_called_once()
            cloud.assert_not_called()
    def test_capture(self):
        def audio(stop):
            yield from [b'\x00\x08'*480]*18+[bytes(960)]*26
        with patch('offline.capture',audio),patch('offline.recognize',return_value='समय बताओ') as decoder:
            token=threading.Event()
            self.o.worker(token,'hi')
            self.assertEqual(decoder.call_args.args[0][:4],b'RIFF')
            self.assertEqual(decoder.call_args.args[1],'hi')
            self.o.active=token
            self.o.stop()
            self.a.r.after_cancel(self.o.timer)
            self.o.poll()
            self.assertNotIn('समय बताओ',self.a.log.get('1.0','end'))
    def test_missing(self):
        with patch('offline.ready',return_value=False),patch('offline.capture') as mic:
            self.o.toggle()
            mic.assert_not_called()
            self.assertIn('Setup',self.o.label.get())
    def test_float(self):
        with patch('offline.capture') as mic,patch('tkinter.Toplevel.deiconify'),patch('tkinter.Tk.deiconify'):
            self.o.show()
            w=self.o.panel
            w.withdraw()
            self.assertTrue(w.overrideredirect())
            self.o.grab(Mock(x_root=10,y_root=10))
            self.o.drag(Mock(x_root=50,y_root=50))
            self.o.restore()
            self.assertEqual(w.state(),'withdrawn')
            mic.assert_not_called()
    def test_cancel(self):
        with patch('offline.ready',return_value=True),patch('offline.threading.Thread') as worker:
            self.o.toggle()
            token=self.o.active
            self.assertIn('MIC ON',self.o.label.get())
            worker.return_value.start.assert_called_once()
            self.o.stop()
            self.assertTrue(token.is_set())
            self.assertIsNone(self.o.active)

    def test_cloud_controls(self):
        o=self.o
        with patch('tkinter.Toplevel.deiconify'),patch('tkinter.Tk.deiconify'),patch('offline.capture') as mic,patch('offline.ready',return_value=True),patch('offline.threading.Thread') as thread:
            o.show()
            self.assertFalse(o.expanded)
            self.assertEqual(o.controls.state(),'withdrawn')
            self.assertTrue(o.panel_image.transparency_get(0,0))
            self.assertEqual(list(offline.LANG),['Auto','Hindi','English','Hinglish'])
            e=Mock(x_root=120,y_root=120)
            o.grab(e)
            o.release(Mock(x_root=155,y_root=175))
            self.assertFalse(o.expanded)
            l,t,r,b=o.bounds()
            for x,y in [(r,b),(l,t),(l,b),(r,t)]:
                o.position(x,y)
                anchor=o.xy
                o.grab(e)
                o.release(e)
                self.assertTrue(o.expanded)
                self.assertEqual(o.xy,anchor)
                cx,cy=o.control_xy
                self.assertTrue(l<=cx<=r-o.controls.winfo_reqwidth())
                self.assertTrue(t<=cy<=b-o.controls.winfo_reqheight())
                o.grab(e)
                o.release(e)
                self.assertFalse(o.expanded)
                self.assertEqual(o.xy,anchor)
            thread.assert_not_called()
            o.grab(e)
            o.release(e)
            o.language.set('Hinglish')
            o.quick.invoke()
            self.assertEqual(thread.call_args.kwargs['args'][1],'hi')
            token=o.active
            o.grab(e)
            o.release(e)
            self.assertTrue(token.is_set())
            self.assertIsNone(o.active)
            o.restore()
            self.assertEqual(o.panel.state(),'withdrawn')
            mic.assert_not_called()
    def test_float_close(self):
        o=self.o
        with patch('tkinter.Toplevel.deiconify'),patch('offline.capture') as mic:
            o.show(expanded=True)
            self.assertEqual(o.exit_button.cget('text'),'Close')
            self.assertEqual(o.exit_button.winfo_manager(),'pack')
            l,t,r,b=o.bounds()
            self.assertLessEqual(o.controls.winfo_reqwidth(),r-l)
            token=o.active=threading.Event()
            with patch.object(self.a.r,'destroy') as destroy,patch.object(self.a,'stop_live',wraps=self.a.stop_live) as stop_live:
                o.exit_button.invoke()
                self.assertTrue(token.is_set())
                self.assertIsNone(o.active)
                stop_live.assert_called_once()
                destroy.assert_called_once()
                mic.assert_not_called()
    def test_float_during_recognition(self):
        with patch('offline.ready',return_value=True),patch('offline.threading.Thread'),patch('tkinter.Toplevel.deiconify'):
            self.o.toggle()
            self.o.show()
            self.assertTrue(self.o.expanded)
            self.assertEqual(self.o.quick.cget('state'),'disabled')
            self.assertTrue(all(m.cget('state')=='disabled' for m in self.o.lang_menus))
            self.o.stop()
            self.assertEqual(self.o.quick.cget('state'),'normal')
            self.assertTrue(all(m.cget('state')=='normal' for m in self.o.lang_menus))

    def test_worker_reuse_and_expiry(self):
        with patch('offline.subprocess.Popen') as launch:
            proc=launch.return_value
            proc.poll.return_value=None
            proc.stdout.readline.side_effect=[b'"Hello"\n',b'"Again"\n']
            self.assertEqual(offline.recognize(b'fake','en',threading.Event()),'Hello')
            timer=offline._idle
            self.assertEqual(offline.recognize(b'fake','hi',threading.Event()),'Again')
            launch.assert_called_once()
            offline.shutdown(timer)
            proc.kill.assert_not_called()
            offline.shutdown(offline._idle)
            proc.kill.assert_called_once()

    def test_failed_worker_recovers(self):
        with patch('offline.subprocess.Popen') as launch:
            proc=launch.return_value
            proc.poll.return_value=None
            proc.stdout.readline.side_effect=[b'',b'"ok"\n']
            self.assertRaises(RuntimeError,offline.recognize,b'fake','auto',threading.Event())
            proc.kill.assert_called_once()
            self.assertEqual(offline.recognize(b'fake','en',threading.Event()),'ok')
            self.assertEqual(launch.call_count,2)
            offline.shutdown()

    def test_cancel_decoder(self):
        stop=threading.Event()
        def cancel(p,data,out):stop.set()
        with patch('offline._exchange',cancel),patch('offline.subprocess.Popen') as launch:
            launch.return_value.poll.return_value=None
            self.assertRaises(TimeoutError,offline.recognize,b'fake','en',stop)
            launch.return_value.kill.assert_called_once()
            self.assertIsNone(offline._proc)
