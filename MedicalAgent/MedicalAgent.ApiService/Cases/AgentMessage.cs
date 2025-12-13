namespace MedicalAgent.ApiService.Cases;

public sealed class AgentMessage
{
    public required string Role { get; init; }

    public required string Content { get; init; }

    public DateTimeOffset Timestamp { get; init; } = DateTimeOffset.UtcNow;

    public string? ToolName { get; init; }
}
