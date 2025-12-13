namespace MedicalAgent.ApiService.Cases.Dto;

public sealed class AgentResponseDto
{
    public Guid CaseId { get; init; }

    public string ResponseText { get; init; } = string.Empty;

    public IReadOnlyList<AgentMessageDto> Timeline { get; init; } = Array.Empty<AgentMessageDto>();
}
