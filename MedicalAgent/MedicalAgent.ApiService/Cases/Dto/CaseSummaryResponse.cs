namespace MedicalAgent.ApiService.Cases.Dto;

public sealed class CaseSummaryResponse
{
    public Guid Id { get; init; }

    public string PatientName { get; init; } = string.Empty;

    public int Age { get; init; }

    public string? Gender { get; init; }

    public string ChiefComplaint { get; init; } = string.Empty;

    public IReadOnlyList<string> ReportedSymptoms { get; init; } = Array.Empty<string>();

    public string Status { get; init; } = string.Empty;

    public DateTimeOffset CreatedAt { get; init; }

    public DateTimeOffset? UpdatedAt { get; init; }

    public IReadOnlyList<AgentMessageDto> Timeline { get; init; } = Array.Empty<AgentMessageDto>();
}
