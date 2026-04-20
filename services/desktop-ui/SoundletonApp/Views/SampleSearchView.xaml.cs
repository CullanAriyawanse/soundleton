using SoundletonApp.Models;
using SoundletonApp.ViewModels;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;

namespace SoundletonApp.Views;

/// <summary>
/// Code-behind for SampleSearchView.xaml.
///
/// This file contains ONLY UI event wiring — the actual business logic lives in
/// SampleSearchViewModel. The drag-drop events are the main reason this code-behind
/// exists: WPF drag-drop cannot be bound directly in XAML, so we handle the event
/// here and immediately delegate to the ViewModel.
/// </summary>
public partial class SampleSearchView : UserControl
{
    public SampleSearchView()
    {
        InitializeComponent();
    }

    private SampleSearchViewModel ViewModel => (SampleSearchViewModel)DataContext;

    private void DropZone_DragOver(object sender, DragEventArgs e)
    {
        // Signal to the OS that we accept file drops (shows the correct cursor)
        e.Effects = e.Data.GetDataPresent(DataFormats.FileDrop)
            ? DragDropEffects.Copy
            : DragDropEffects.None;
        e.Handled = true;
    }

    private void DropZone_Drop(object sender, DragEventArgs e)
    {
        if (!e.Data.GetDataPresent(DataFormats.FileDrop)) return;

        var files = (string[])e.Data.GetData(DataFormats.FileDrop);
        var firstFile = files.FirstOrDefault();
        if (firstFile is null) return;

        // Delegate the actual search to the ViewModel — no business logic here
        _ = ViewModel.SearchWithFileCommand.ExecuteAsync(firstFile);
    }

    private void ResultItem_DoubleClick(object sender, MouseButtonEventArgs e)
    {
        if (sender is ListViewItem { DataContext: SampleResult result })
        {
            ViewModel.RevealInExplorerCommand.Execute(result);
        }
    }
}
