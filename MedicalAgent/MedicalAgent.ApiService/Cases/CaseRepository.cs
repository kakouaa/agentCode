using System.Collections.Concurrent;

namespace MedicalAgent.ApiService.Cases;

public sealed class CaseRepository
{
    private readonly ConcurrentDictionary<Guid, DiagnosticCase> _store = new();

    public Task<DiagnosticCase> CreateAsync(DiagnosticCase entity, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(entity);
        _store[entity.Id] = entity;
        return Task.FromResult(entity);
    }

    public Task<IReadOnlyCollection<DiagnosticCase>> GetAllAsync(CancellationToken cancellationToken = default)
    {
        IReadOnlyCollection<DiagnosticCase> snapshot = _store.Values
            .OrderByDescending(c => c.CreatedAt)
            .ToList()
            .AsReadOnly();

        return Task.FromResult(snapshot);
    }

    public Task<DiagnosticCase?> GetAsync(Guid id, CancellationToken cancellationToken = default)
    {
        _store.TryGetValue(id, out var entity);
        return Task.FromResult(entity);
    }

    public Task UpdateAsync(DiagnosticCase entity, CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(entity);
        _store[entity.Id] = entity;
        return Task.CompletedTask;
    }
}
