using Microsoft.Extensions.DependencyInjection;
using SoundletonApp.ViewModels;
using System.Windows;

namespace SoundletonApp;

public partial class MainWindow : Window
{
    public MainWindow(
        SampleSearchViewModel sampleSearchViewModel,
        KnowledgeViewModel knowledgeViewModel,
        TeachViewModel teachViewModel)
    {
        InitializeComponent();

        // Assign DataContexts to each view.
        // This wires the MVVM bindings — the Views read from and write to these ViewModels.
        SampleSearchView.DataContext = sampleSearchViewModel;
        KnowledgeView.DataContext = knowledgeViewModel;
        TeachView.DataContext = teachViewModel;
    }
}
