using SoundletonApp.Models;
using System.Net.Http;
using System.Net.Http.Json;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace SoundletonApp.Services;

/// <summary>
/// Typed HTTP client for the Python knowledge-api service.
/// Handles the /ask and /teach endpoints.
/// </summary>
public class KnowledgeApiClient
{
    private readonly HttpClient _httpClient;

    private static readonly JsonSerializerOptions _jsonOptions = new()
    {
        PropertyNameCaseInsensitive = true,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
    };

    public KnowledgeApiClient(HttpClient httpClient)
    {
        _httpClient = httpClient;
    }

    /// <summary>
    /// Ask a natural language question about Ableton effects.
    /// </summary>
    /// <param name="question">e.g. "How do I dampen the sound of a sample?"</param>
    /// <param name="cancellationToken">Cancellation token.</param>
    /// <returns>The generated answer with source knowledge chunks.</returns>
    public async Task<AskResponse> AskAsync(
        string question,
        CancellationToken cancellationToken = default)
    {
        var response = await _httpClient.PostAsJsonAsync(
            "/ask",
            new { question },
            cancellationToken);
        response.EnsureSuccessStatusCode();

        var result = await response.Content.ReadFromJsonAsync<AskResponse>(_jsonOptions, cancellationToken);
        return result ?? new AskResponse { Answer = "No response received." };
    }

    /// <summary>
    /// Teach the system a new fact about Ableton effects.
    /// </summary>
    /// <param name="statement">e.g. "Using EQ Eight with highs at 0 significantly dampens sound."</param>
    /// <param name="cancellationToken">Cancellation token.</param>
    /// <returns>Confirmation that the statement was stored.</returns>
    public async Task<TeachResponse> TeachAsync(
        string statement,
        CancellationToken cancellationToken = default)
    {
        var response = await _httpClient.PostAsJsonAsync(
            "/teach",
            new { statement },
            cancellationToken);
        response.EnsureSuccessStatusCode();

        var result = await response.Content.ReadFromJsonAsync<TeachResponse>(_jsonOptions, cancellationToken);
        return result ?? new TeachResponse { Stored = false, Message = "Unknown error." };
    }
}
