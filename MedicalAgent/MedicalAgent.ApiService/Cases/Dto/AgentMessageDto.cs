namespace MedicalAgent.ApiService.Cases.Dto;

public sealed class AgentMessageDto
{
    public string Role { get; init; } = string.Empty;

    public string Content { get; init; } = string.Empty;

    public DateTimeOffset Timestamp { get; init; }

    public string? ToolName { get; init; }
}
