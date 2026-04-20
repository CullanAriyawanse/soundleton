using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using SoundletonApp.Models;
using SoundletonApp.Services;
using System.Collections.ObjectModel;
using System.Net.Http;

namespace SoundletonApp.ViewModels;

/// <summary>
/// ViewModel for the Q&amp;A tab.
/// Handles asking questions about Ableton effects via the RAG pipeline.
/// </summary>
public partial class KnowledgeViewModel : ObservableObject
{
    private readonly KnowledgeApiClient _apiClient;

    public KnowledgeViewModel(KnowledgeApiClient apiClient)
    {
        _apiClient = apiClient;
    }

    [ObservableProperty]
    private string _question = string.Empty;

    [ObservableProperty]
    private string _answer = string.Empty;

    [ObservableProperty]
    private bool _isLoading;

    [ObservableProperty]
    private string _statusMessage = "Ask a question about Ableton effects.";

    public ObservableCollection<SourceChunk> Sources { get; } = [];

    [RelayCommand(CanExecute = nameof(CanAsk))]
    public async Task AskAsync()
    {
        if (string.IsNullOrWhiteSpace(Question)) return;

        Sources.Clear();
        Answer = string.Empty;
        IsLoading = true;
        StatusMessage = "Thinking...";

        try
        {
            var response = await _apiClient.AskAsync(Question);
            Answer = response.Answer;

            foreach (var source in response.Sources)
            {
                Sources.Add(source);
            }

            StatusMessage = "Answer generated.";
        }
        catch (HttpRequestException ex)
        {
            StatusMessage = $"Error connecting to knowledge-api: {ex.Message}. Is Docker Compose running?";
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

    private bool CanAsk() => !string.IsNullOrWhiteSpace(Question) && !IsLoading;
}
