using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Windows.Forms;

// Visible for the entire session; closing this notice revokes local control.
static class RemoteNotice {
    [STAThread] static void Main(string[] args) {
        int parent;
        if(args.Length!=6 || args[0]!="--parent" || args[2]!="--operator" || args[4]!="--ready" || !Int32.TryParse(args[1],out parent)) return;
        Application.EnableVisualStyles();
        Form form=new Form { Text="PRINTER-TAB · Soporte remoto activo", TopMost=true,
            StartPosition=FormStartPosition.Manual, FormBorderStyle=FormBorderStyle.FixedToolWindow,
            Size=new Size(580,105), MaximizeBox=false, MinimizeBox=false, ShowInTaskbar=true,
            BackColor=Color.FromArgb(18,52,86) };
        Rectangle area=Screen.PrimaryScreen.WorkingArea;
        form.Location=new Point(Math.Max(area.Left,area.Right-form.Width-16),area.Top+8);
        Label label=new Label { Text="Soporte remoto activo por "+args[3], ForeColor=Color.White,
            AutoEllipsis=true, Location=new Point(12,10), Size=new Size(540,22) };
        Button stop=new Button { Text="Detener soporte", Location=new Point(380,35), Size=new Size(165,28) };
        stop.Click+=(s,e)=>form.Close();form.Controls.Add(label);form.Controls.Add(stop);
        form.Shown+=(s,e)=>{try {File.WriteAllText(args[5],"ready");}catch {form.Close();}};
        DateTime expires=DateTime.UtcNow.AddMinutes(16);
        Timer timer=new Timer { Interval=1000 };
        timer.Tick+=(s,e)=>{try { if(Process.GetProcessById(parent).HasExited || DateTime.UtcNow>expires)form.Close(); } catch {form.Close();}};
        timer.Start();Application.Run(form);timer.Dispose();
    }
}
