using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;
internal static class HydraTrainer {
    [STAThread] private static void Main() {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        try {
            string entry = Path.Combine(root, @"app\inicio.py");
            string venv = Path.Combine(root, @"componentes\interface");
            string pythonw = Path.Combine(venv, @"Scripts\pythonw.exe");
            // Once the interface environment is ready, open Python directly. PowerShell only prepares a missing environment.
            if (File.Exists(entry) && File.Exists(pythonw) && File.Exists(Path.Combine(venv, ".interface-pronta"))) {
                var app = new ProcessStartInfo(pythonw, "-X utf8 -B \"" + entry + "\"");
                app.WorkingDirectory = root;
                app.UseShellExecute = false;
                app.EnvironmentVariables["PYTHONUTF8"] = "1";
                app.EnvironmentVariables["PYTHONDONTWRITEBYTECODE"] = "1";
                Process.Start(app);
                return;
            }
            string script = Path.Combine(root, "Abrir.ps1");
            if (!File.Exists(script)) throw new IOException("Arquivos do HydraTrainStudio ausentes. Instale novamente com HydraTrainStudio-Windows.exe.");
            var cmd = new ProcessStartInfo(Path.Combine(Environment.SystemDirectory, @"WindowsPowerShell\v1.0\powershell.exe"), "-NoProfile -ExecutionPolicy Bypass -File \"" + script + "\"");
            cmd.WorkingDirectory = root;
            cmd.UseShellExecute = false;
            cmd.CreateNoWindow = true;
            Process.Start(cmd);
        } catch (Exception e) { MessageBox.Show(e.Message, "HydraTrainStudio"); }
    }
}
