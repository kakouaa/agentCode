namespace MedicalAgent.ApiService.Cases;

public sealed class DiagnosticCase
{
    public Guid Id { get; init; } = Guid.NewGuid();

    public string PatientName { get; set; } = string.Empty;

    public int Age { get; set; }

    public string? Gender { get; set; }

    public string ChiefComplaint { get; set; } = string.Empty;

    public List<string> ReportedSymptoms { get; set; } = [];

    public DateTimeOffset CreatedAt { get; init; } = DateTimeOffset.UtcNow;

    public DateTimeOffset? UpdatedAt { get; set; }

    public string Status { get; set; } = "draft";

    public List<AgentMessage> Timeline { get; set; } = [];
}
