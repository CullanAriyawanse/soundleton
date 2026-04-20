using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using SoundletonApp.Models;
using SoundletonApp.Services;
using System.Collections.ObjectModel;
using System.IO;
using System.Net.Http;

namespace SoundletonApp.ViewModels;

/// <summary>
/// ViewModel for the Sample Search tab.
///
/// This class handles all the logic for the drag-and-drop sample search feature.
/// The View (SampleSearchView.xaml) binds to properties here and calls commands,
/// but contains no business logic itself — that's what MVVM means in practice.
/// </summary>
public partial class SampleSearchViewModel : ObservableObject
{
    private readonly SampleApiClient _apiClient;

    public SampleSearchViewModel(SampleApiClient apiClient)
    {
        _apiClient = apiClient;
    }

    [ObservableProperty]
    private string _statusMessage = "Drop an audio file here to search for similar samples.";

    [ObservableProperty]
    private bool _isLoading;

    [ObservableProperty]
    private string? _droppedFilePath;

    // ObservableCollection automatically notifies the ListView when items change
    public ObservableCollection<SampleResult> Results { get; } = [];

    /// <summary>
    /// Called when the user drops an audio file onto the drop zone.
    /// The View's code-behind calls this method after handling the DragDrop event.
    /// </summary>
    [RelayCommand]
    public async Task SearchWithFileAsync(string filePath)
    {
        DroppedFilePath = filePath;
        Results.Clear();
        IsLoading = true;
        StatusMessage = $"Searching for samples similar to '{Path.GetFileName(filePath)}'...";

        try
        {
            var results = await _apiClient.SearchAsync(filePath);

            foreach (var result in results)
            {
                Results.Add(result);
            }

            StatusMessage = results.Count > 0
                ? $"Found {results.Count} similar samples."
                : "No similar samples found. Try lowering the score threshold or indexing more samples.";
        }
        catch (HttpRequestException ex)
        {
            StatusMessage = $"Error connecting to sample-api: {ex.Message}. Is Docker Compose running?";
        }
        catch (Exception ex)
        {
            StatusMessage = $"Unexpected error: {ex.Message}";
        }
        finally
        {
            IsLoading = false;
        }
    }

    /// <summary>
    /// Opens the folder containing the selected sample in Windows Explorer.
    /// </summary>
    [RelayCommand]
    public void RevealInExplorer(SampleResult? result)
    {
        if (result is null) return;
        var directory = Path.GetDirectoryName(result.Path);
        if (directory is not null && Directory.Exists(directory))
        {
            System.Diagnostics.Process.Start("explorer.exe", $"/select,\"{result.Path}\"");
        }
    }
}
