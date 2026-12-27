using Microsoft.Web.WebView2.WinForms;

namespace SEARSAdmin;

public partial class Form1 : Form
{
    private readonly WebView2 web = new WebView2 { Dock = DockStyle.Fill };

    public Form1()
    {
        InitializeComponent();
        Text = "SEARS Administrator";
        WindowState = FormWindowState.Maximized;
        Controls.Add(web);
        Load += async (s, e) =>
        {
            await web.EnsureCoreWebView2Async();
            web.Source = new Uri("http://127.0.0.1:8000/login.html");
        };
    }
}