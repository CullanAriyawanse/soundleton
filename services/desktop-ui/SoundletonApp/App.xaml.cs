using Microsoft.Extensions.DependencyInjection;
using SoundletonApp.Services;
using SoundletonApp.ViewModels;
using System.Windows;

namespace SoundletonApp;

public partial class App : Application
{
    private ServiceProvider? _serviceProvider;

    protected override void OnStartup(StartupEventArgs e)
    {
        base.OnStartup(e);

        // Register services and view models in the DI container.
        // This wires everything together so ViewModels never create their own
        // HttpClients — a good practice called Dependency Injection.
        var services = new ServiceCollection();

        services.AddHttpClient<SampleApiClient>(client =>
        {
            client.BaseAddress = new Uri(GetApiBaseUrl("SAMPLE_API_URL", "http://localhost:8000"));
        });

        services.AddHttpClient<KnowledgeApiClient>(client =>
        {
            client.BaseAddress = new Uri(GetApiBaseUrl("KNOWLEDGE_API_URL", "http://localhost:8001"));
        });

        services.AddTransient<SampleSearchViewModel>();
        services.AddTransient<KnowledgeViewModel>();
        services.AddTransient<TeachViewModel>();
        services.AddTransient<MainWindow>();

        _serviceProvider = services.BuildServiceProvider();

        var mainWindow = _serviceProvider.GetRequiredService<MainWindow>();
        mainWindow.Show();
    }

    protected override void OnExit(ExitEventArgs e)
    {
        _serviceProvider?.Dispose();
        base.OnExit(e);
    }

    private static string GetApiBaseUrl(string envVar, string defaultUrl)
    {
        return Environment.GetEnvironmentVariable(envVar) ?? defaultUrl;
    }
}
