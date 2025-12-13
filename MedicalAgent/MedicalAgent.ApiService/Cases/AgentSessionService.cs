using MedicalAgent.ApiService.Agents;
using MedicalAgent.ApiService.Cases.Dto;
using Microsoft.Agents.AI;
using Microsoft.Agents.AI.Hosting;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;

namespace MedicalAgent.ApiService.Cases;

public sealed class AgentSessionService
{
    private readonly CaseRepository _repository;
    private readonly IServiceProvider _serviceProvider;
    private readonly IOptionsMonitor<ClinicalAgentOptions> _agentOptions;
    private readonly ILogger<AgentSessionService> _logger;

    public AgentSessionService(
        CaseRepository repository,
        IServiceProvider serviceProvider,
        IOptionsMonitor<ClinicalAgentOptions> agentOptions,
        ILogger<AgentSessionService> logger)
    {
        _repository = repository;
        _serviceProvider = serviceProvider;
        _agentOptions = agentOptions;
        _logger = logger;
    }

    public async Task<AgentResponseDto?> RunAsync(Guid caseId, RunAgentRequest request, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(request);

        var diagnosticCase = await _repository.GetAsync(caseId, cancellationToken).ConfigureAwait(false);
        if (diagnosticCase is null)
        {
            return null;
        }

        var agentName = _agentOptions.CurrentValue.Name;
        var agent = _serviceProvider.GetRequiredKeyedService<AIAgent>(agentName);
        var threadStore = _serviceProvider.GetKeyedService<AgentThreadStore>(agentName);
        var conversationId = caseId.ToString("N");

        var thread = threadStore is not null
            ? await threadStore.GetThreadAsync(agent, conversationId, cancellationToken).ConfigureAwait(false)
            : agent.GetNewThread();

        diagnosticCase.Timeline.Add(new AgentMessage
        {
            Role = "user",
            Content = request.Prompt,
            Timestamp = DateTimeOffset.UtcNow
        });

        AgentRunResponse response;
        try
        {
            response = await agent.RunAsync(request.Prompt, thread, cancellationToken: cancellationToken)
                .ConfigureAwait(false);
        }
        catch (Exception ex)
        {
            _logger.LogError(ex, "Agent execution failed for case {CaseId}", caseId);
            throw;
        }

        diagnosticCase.Timeline.Add(new AgentMessage
        {
            Role = "assistant",
            Content = response.Text,
            Timestamp = DateTimeOffset.UtcNow
        });
        diagnosticCase.Status = "agent-updated";
        diagnosticCase.UpdatedAt = DateTimeOffset.UtcNow;
        await _repository.UpdateAsync(diagnosticCase, cancellationToken).ConfigureAwait(false);

        if (threadStore is not null)
        {
            await threadStore.SaveThreadAsync(agent, conversationId, thread, cancellationToken).ConfigureAwait(false);
        }

        return new AgentResponseDto
        {
            CaseId = diagnosticCase.Id,
            ResponseText = response.Text,
            Timeline = diagnosticCase.Timeline
                .OrderBy(t => t.Timestamp)
                .Select(t => new AgentMessageDto
                {
                    Role = t.Role,
                    Content = t.Content,
                    Timestamp = t.Timestamp,
                    ToolName = t.ToolName
                })
                .ToList()
                .AsReadOnly()
        };
    }
}
