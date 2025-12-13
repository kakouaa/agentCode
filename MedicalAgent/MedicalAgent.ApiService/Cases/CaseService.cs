using MedicalAgent.ApiService.Cases.Dto;

namespace MedicalAgent.ApiService.Cases;

public sealed class CaseService
{
    private readonly CaseRepository _repository;

    public CaseService(CaseRepository repository)
    {
        _repository = repository;
    }

    public async Task<CaseSummaryResponse> CreateAsync(CreateCaseRequest request, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(request);

        var entity = new DiagnosticCase
        {
            PatientName = request.PatientName,
            Age = request.Age,
            Gender = request.Gender,
            ChiefComplaint = request.ChiefComplaint,
            ReportedSymptoms = request.ReportedSymptoms.Where(s => !string.IsNullOrWhiteSpace(s)).Distinct().ToList(),
            Status = "draft"
        };

        await _repository.CreateAsync(entity, cancellationToken).ConfigureAwait(false);
        return Map(entity);
    }

    public async Task<IReadOnlyList<CaseSummaryResponse>> ListAsync(CancellationToken cancellationToken)
    {
        var cases = await _repository.GetAllAsync(cancellationToken).ConfigureAwait(false);
        return cases.Select(Map).ToList();
    }

    public async Task<CaseSummaryResponse?> GetAsync(Guid id, CancellationToken cancellationToken)
    {
        var entity = await _repository.GetAsync(id, cancellationToken).ConfigureAwait(false);
        return entity is null ? null : Map(entity);
    }

    internal static CaseSummaryResponse Map(DiagnosticCase entity)
    {
        return new CaseSummaryResponse
        {
            Id = entity.Id,
            PatientName = entity.PatientName,
            Age = entity.Age,
            Gender = entity.Gender,
            ChiefComplaint = entity.ChiefComplaint,
            ReportedSymptoms = entity.ReportedSymptoms.AsReadOnly(),
            Status = entity.Status,
            CreatedAt = entity.CreatedAt,
            UpdatedAt = entity.UpdatedAt,
            Timeline = entity.Timeline
                .OrderBy(m => m.Timestamp)
                .Select(m => new AgentMessageDto
                {
                    Role = m.Role,
                    Content = m.Content,
                    Timestamp = m.Timestamp,
                    ToolName = m.ToolName
                })
                .ToList()
                .AsReadOnly()
        };
    }
}
