using SoundletonApp.Models;
using System.IO;
using System.Net.Http;
using System.Net.Http.Json;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace SoundletonApp.Services;

/// <summary>
/// Typed HTTP client for the Python sample-api service.
///
/// This class handles all HTTP communication with the /search endpoint.
/// ViewModels call methods on this class and receive strongly-typed model
/// objects — they never deal with raw HTTP or JSON directly.
/// </summary>
public class SampleApiClient
{
    private readonly HttpClient _httpClient;

    private static readonly JsonSerializerOptions _jsonOptions = new()
    {
        PropertyNameCaseInsensitive = true,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
    };

    public SampleApiClient(HttpClient httpClient)
    {
        _httpClient = httpClient;
    }

    /// <summary>
    /// Upload an audio file and retrieve a ranked list of similar samples.
    /// </summary>
    /// <param name="filePath">Local path to the audio file to search with.</param>
    /// <param name="topK">Maximum number of results to return.</param>
    /// <param name="scoreThreshold">Minimum similarity score (0.0 – 1.0).</param>
    /// <param name="cancellationToken">Cancellation token for the request.</param>
    /// <returns>A list of SampleResult ordered by similarity (most similar first).</returns>
    public async Task<List<SampleResult>> SearchAsync(
        string filePath,
        int topK = 20,
        float scoreThreshold = 0.4f,
        CancellationToken cancellationToken = default)
    {
        using var content = new MultipartFormDataContent();
        var fileBytes = await File.ReadAllBytesAsync(filePath, cancellationToken);
        var fileContent = new ByteArrayContent(fileBytes);
        fileContent.Headers.ContentType = new("audio/wav");
        content.Add(fileContent, "file", Path.GetFileName(filePath));

        var url = $"/search?top_k={topK}&score_threshold={scoreThreshold}";
        var response = await _httpClient.PostAsync(url, content, cancellationToken);
        response.EnsureSuccessStatusCode();

        var result = await response.Content.ReadFromJsonAsync<SearchApiResponse>(_jsonOptions, cancellationToken);
        return result?.Results ?? [];
    }

    // Internal DTO that mirrors the Python SearchResponse schema
    private class SearchApiResponse
    {
        public List<SampleResult> Results { get; init; } = [];
        public float QueryDurationMs { get; init; }
    }
}
