using Moq;
using SoundletonApp.Models;
using SoundletonApp.Services;
using SoundletonApp.ViewModels;
using Xunit;

namespace SoundletonApp.Tests.ViewModels;

public class SampleSearchViewModelTests
{
    [Fact]
    public async Task SearchWithFile_PopulatesResults()
    {
        // Arrange
        var mockClient = new Mock<SampleApiClient>(null!);
        mockClient
            .Setup(c => c.SearchAsync(It.IsAny<string>(), It.IsAny<int>(), It.IsAny<float>(), It.IsAny<CancellationToken>()))
            .ReturnsAsync(new List<SampleResult>
            {
                new() { Path = "D:/Ableton/kick.wav", Score = 0.92f, Pack = "Beat Tools", Category = "One-Shots", Source = "factory" },
                new() { Path = "D:/Ableton/kick2.wav", Score = 0.81f, Pack = "Beat Tools", Category = "One-Shots", Source = "factory" },
            });

        var vm = new SampleSearchViewModel(mockClient.Object);

        // Act
        await vm.SearchWithFileCommand.ExecuteAsync("fake_path.wav");

        // Assert
        Assert.Equal(2, vm.Results.Count);
        Assert.Equal(0.92f, vm.Results[0].Score);
    }

    [Fact]
    public async Task SearchWithFile_SetsStatusMessageOnSuccess()
    {
        var mockClient = new Mock<SampleApiClient>(null!);
        mockClient
            .Setup(c => c.SearchAsync(It.IsAny<string>(), It.IsAny<int>(), It.IsAny<float>(), It.IsAny<CancellationToken>()))
            .ReturnsAsync(new List<SampleResult> { new() { Score = 0.8f } });

        var vm = new SampleSearchViewModel(mockClient.Object);
        await vm.SearchWithFileCommand.ExecuteAsync("test.wav");

        Assert.Contains("1 similar", vm.StatusMessage);
    }

    [Fact]
    public async Task SearchWithFile_HandlesHttpError()
    {
        var mockClient = new Mock<SampleApiClient>(null!);
        mockClient
            .Setup(c => c.SearchAsync(It.IsAny<string>(), It.IsAny<int>(), It.IsAny<float>(), It.IsAny<CancellationToken>()))
            .ThrowsAsync(new HttpRequestException("Connection refused"));

        var vm = new SampleSearchViewModel(mockClient.Object);
        await vm.SearchWithFileCommand.ExecuteAsync("test.wav");

        Assert.Contains("Error connecting", vm.StatusMessage);
        Assert.Empty(vm.Results);
    }
}
