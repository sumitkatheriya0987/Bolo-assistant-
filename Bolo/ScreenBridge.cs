using System;
using System.IO;
using System.Text;
using System.Diagnostics;
using System.Windows.Forms;
using System.Windows.Automation;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using A=System.Windows.Automation.AutomationElement;
class ScreenBridge {
 public class Request {public int pid;public long hwnd;public long stamp;public string title,op,arg,id,before,input;}
 static JavaScriptSerializer json=new JavaScriptSerializer();
 [DllImport("user32.dll")]static extern bool IsWindowVisible(IntPtr hwnd);
 [DllImport("user32.dll")]static extern IntPtr SendMessageTimeout(IntPtr hwnd,uint msg,IntPtr a,IntPtr b,uint flags,uint timeout,out IntPtr result);
 [DllImport("user32.dll")]static extern bool IsChild(IntPtr parent,IntPtr child);
 [DllImport("user32.dll",EntryPoint="GetWindowLongW")]static extern int Style(IntPtr h,int index);
 [DllImport("user32.dll",EntryPoint="SendMessageTimeoutW",CharSet=CharSet.Unicode)]static extern IntPtr SetText(IntPtr hwnd,uint msg,IntPtr a,string b,uint flags,uint timeout,out IntPtr result);
 [DllImport("user32.dll")]static extern bool IsIconic(IntPtr h);
 [DllImport("user32.dll")]static extern bool IsWindowEnabled(IntPtr h);
 static bool Allowed(Process p){
  string path=p.MainModule.FileName;
  string windows=Environment.GetFolderPath(Environment.SpecialFolder.Windows);
  return path.Equals(Application.ExecutablePath,StringComparison.OrdinalIgnoreCase) ||
   path.Equals(Path.Combine(windows,"System32","notepad.exe"),StringComparison.OrdinalIgnoreCase) ||
   path.Equals(Path.Combine(windows,"notepad.exe"),StringComparison.OrdinalIgnoreCase) ||
   (path.StartsWith(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),"WindowsApps","Microsoft.WindowsNotepad_"),StringComparison.OrdinalIgnoreCase)&&path.EndsWith(@"\Notepad\Notepad.exe",StringComparison.OrdinalIgnoreCase));
 }
 static bool Sensitive(string s){return Regex.IsMatch(s,@"password|passcode|credential|secret|token|api.key|private.key|otp|bank|credit.card|पासवर्ड|\bpin\b",RegexOptions.IgnoreCase);}
 delegate bool Callback(IntPtr h, IntPtr data);
 [DllImport("user32.dll")]static extern bool EnumWindows(Callback cb,IntPtr data);
 [DllImport("user32.dll")]static extern uint GetWindowThreadProcessId(IntPtr h,out int pid);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)]static extern int GetWindowText(IntPtr h,StringBuilder title,int count);
 static int Owner(IntPtr h){int pid;GetWindowThreadProcessId(h,out pid);return pid;}
 static string Title(IntPtr h){var b=new StringBuilder(1024);GetWindowText(h,b,1024);return b.ToString();}
 static object ListWindows(Request r){
  var rows=new List<object>();
  var processes=new Dictionary<int,Process>();
  foreach(string name in new[]{"notepad","ScreenBridge"})foreach(Process proc in Process.GetProcessesByName(name))
   if(r.pid==0||proc.Id==r.pid)processes[proc.Id]=proc;
  EnumWindows(delegate(IntPtr h,IntPtr unused){
   try{
    Process p;
    if(!IsWindowVisible(h)||!processes.TryGetValue(Owner(h),out p)||!Allowed(p))return true;
    string title=Title(h);
    if(title.Length>0&&!Sensitive(title)&&(String.IsNullOrEmpty(r.title)||title.Contains(r.title)))
     rows.Add(new{pid=p.Id,hwnd=h.ToInt64(),stamp=p.StartTime.ToFileTimeUtc(),title});
   }catch{}
   return true;
  },IntPtr.Zero);
  return rows;
 }
 static object Run(Request r){
  if(r.op=="list")return ListWindows(r);
  Process p=Process.GetProcessById(r.pid);
  IntPtr h=new IntPtr(r.hwnd);
  if(!Allowed(p)||p.StartTime.ToFileTimeUtc()!=r.stamp||Owner(h)!=r.pid||Title(h)!=r.title||!IsWindowVisible(h)||Sensitive(r.title))throw new Exception();
  A root=A.FromHandle(h);
  if(root.Current.ProcessId!=r.pid||!IsWindowEnabled(h)||IsIconic(h))throw new Exception();
  bool demo=p.ProcessName=="ScreenBridge";
  var rows=new List<object>();
  var elements=root.FindAll(TreeScope.Descendants,demo?(Condition)new OrCondition(
   new PropertyCondition(A.ControlTypeProperty,ControlType.Edit),new PropertyCondition(A.ControlTypeProperty,ControlType.Document),
   new PropertyCondition(A.ControlTypeProperty,ControlType.Text),new PropertyCondition(A.ControlTypeProperty,ControlType.Button)):
   new OrCondition(new PropertyCondition(A.ControlTypeProperty,ControlType.Document),
     new AndCondition(new PropertyCondition(A.ControlTypeProperty,ControlType.Edit),new PropertyCondition(A.AutomationIdProperty,"15"))));
  foreach(A el in elements){
   var c=el.Current;
   // Do not collect other tab labels, status text, search or replace fields.
   if(!demo){
    bool document=c.ControlType==ControlType.Document;
    bool classic=c.ControlType==ControlType.Edit&&c.ClassName=="Edit"&&c.AutomationId=="15";
    if(!document&&!classic)continue;
   }
   if(c.ProcessId!=r.pid||c.IsOffscreen||!c.IsEnabled||c.IsPassword||Sensitive(c.Name+" "+c.AutomationId))continue;
   string id=String.Join(".",el.GetRuntimeId());
   if(r.op!="inspect"&&r.id!=id)continue;
   bool field=c.ControlType==ControlType.Edit||c.ControlType==ControlType.Document;
   bool button=c.ControlType==ControlType.Button;
   string name=c.Name.Length>100?c.Name.Substring(0,100):c.Name;
   if(name=="")name=field?"Editor":"Unnamed";
   object obj;
   var value=el.TryGetCurrentPattern(ValuePattern.Pattern,out obj)?(ValuePattern)obj:null;
   var text=el.TryGetCurrentPattern(TextPattern.Pattern,out obj)?(TextPattern)obj:null;
   string sample="";
   if(field){
    if(text!=null)sample=text.DocumentRange.GetText(600);
    else if(value!=null)sample=value.Current.Value;
    else continue;
    if(sample.Length>600)sample=sample.Substring(0,600);
    if(Sensitive(sample))continue;
   }
   bool editor=field&&(demo?name=="Notes":Regex.IsMatch(c.ClassName,@"^(Edit|RichEdit.*)$",RegexOptions.IgnoreCase));
   IntPtr handle=new IntPtr(c.NativeWindowHandle),length;
   bool native=editor&&IsChild(h,handle)&&Regex.IsMatch(c.ClassName,@"^(WindowsForms10\.EDIT\..*|Edit|RichEdit.*)$",RegexOptions.IgnoreCase);
   bool emptyNative=native&&(Style(handle,-16)&0x820)==0&&SendMessageTimeout(handle,14,IntPtr.Zero,IntPtr.Zero,2,800,out length)!=IntPtr.Zero&&length==IntPtr.Zero;
   bool writable=editor&&sample==""&&(value!=null?(!value.Current.IsReadOnly&&value.Current.Value==""):emptyNative);
   bool clickable=button&&demo&&(name=="Next"||name=="Previous");
   if(r.op=="inspect"){
    rows.Add(new{id,name,kind=button?"Button":field?"Field":"Text",sample,writable,clickable,editor});
    continue;
   }
   p.Refresh();
   if(Owner(h)!=r.pid||Title(h)!=r.title||name!=r.arg||sample!=r.before||el.Current.IsOffscreen||el.Current.IsPassword)throw new Exception();
   if(r.op=="click"&&clickable){((InvokePattern)el.GetCurrentPattern(InvokePattern.Pattern)).Invoke();return true;}
   if(r.op=="type"&&writable&&r.input.Length>0&&r.input.Length<=400&&!Sensitive(r.input)&&!Regex.IsMatch(r.input,@"[\p{C}]")){
    if(value!=null)value.SetValue(r.input);
    else {IntPtr res;if(SetText(handle,12,IntPtr.Zero,r.input,2,800,out res)==IntPtr.Zero||res==IntPtr.Zero)throw new Exception();}
    return true;
   }
   if(editor&&(r.op=="down"||r.op=="up")){
    int sign=r.op=="down"?1:-1;
    if(native){
     IntPtr res,first,last;
     if(SendMessageTimeout(handle,206,IntPtr.Zero,IntPtr.Zero,2,800,out first)==IntPtr.Zero)throw new Exception();
     if(SendMessageTimeout(handle,182,IntPtr.Zero,new IntPtr(sign*6),2,800,out res)==IntPtr.Zero)throw new Exception();
     if(SendMessageTimeout(handle,206,IntPtr.Zero,IntPtr.Zero,2,800,out last)==IntPtr.Zero)throw new Exception();
     if((last.ToInt64()-first.ToInt64())*sign<=0)throw new Exception();
     return true;
    }
    if(el.TryGetCurrentPattern(ScrollPattern.Pattern,out obj)&&((ScrollPattern)obj).Current.VerticallyScrollable){
     ((ScrollPattern)obj).Scroll(ScrollAmount.NoAmount,sign>0?ScrollAmount.LargeIncrement:ScrollAmount.LargeDecrement);return true;
    }

   }
  }
  if(r.op=="inspect"){
   p.Refresh();
   if(Owner(h)!=r.pid||Title(h)!=r.title||(!demo&&rows.Count>1))throw new Exception();
   return rows;
  }
  throw new Exception();
 }
 static void Practice(){
  var f=new Form{Text="Bolo practice",Width=480,Height=375};
  var label=new Label{Text="Page 1",Left=18,Top=12,Width=250};
  var edit=new TextBox{AccessibleName="Notes",Left=18,Top=45,Width=422,Height=220,Multiline=true,ScrollBars=ScrollBars.Vertical};
  var next=new Button{Text="Next",Left=115,Top=280};
  var prev=new Button{Text="Previous",Left=18,Top=280};
  int page=1;
  next.Click+=(s,e)=>label.Text="Page "+(++page);
  prev.Click+=(s,e)=>label.Text="Page "+(page=Math.Max(1,page-1));
  f.Controls.AddRange(new Control[]{label,edit,next,prev});
  Application.Run(f);
 }
 [STAThread]static int Main(string[] args){
  if(args.Length==1&&args[0]=="practice"){Practice();return 0;}
  try{Console.InputEncoding=new UTF8Encoding(false);Console.OutputEncoding=new UTF8Encoding(false);
   Console.Write(json.Serialize(Run(json.Deserialize<Request>(Console.ReadLine()))));return 0;
  }catch{return 1;}
 }
}

