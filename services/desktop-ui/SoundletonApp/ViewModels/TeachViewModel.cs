using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using SoundletonApp.Services;
using System.Net.Http;

namespace SoundletonApp.ViewModels;

/// <summary>
/// ViewModel for the Teach tab.
/// Handles injecting new knowledge into the RAG knowledge base.
/// </summary>
public partial class TeachViewModel : ObservableObject
{
    private readonly KnowledgeApiClient _apiClient;

    public TeachViewModel(KnowledgeApiClient apiClient)
    {
        _apiClient = apiClient;
    }

    [ObservableProperty]
    private string _statement = string.Empty;

    [ObservableProperty]
    private bool _isLoading;

    [ObservableProperty]
    private string _statusMessage =
        "Type a fact about Ableton effects and click Teach.\n" +
        "Example: \"Using EQ Eight and setting highs and mediums to 0 will significantly dampen the sound.\"";

    [RelayCommand(CanExecute = nameof(CanTeach))]
    public async Task TeachAsync()
    {
        if (string.IsNullOrWhiteSpace(Statement)) return;

        IsLoading = true;
        StatusMessage = "Storing knowledge...";

        try
        {
            var response = await _apiClient.TeachAsync(Statement);

            if (response.Stored)
            {
                StatusMessage = "Knowledge stored. The system will use this in future answers.";
                Statement = string.Empty;
            }
            else
            {
                StatusMessage = $"Failed to store: {response.Message}";
            }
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

    private bool CanTeach() => !string.IsNullOrWhiteSpace(Statement) && !IsLoading;
}
