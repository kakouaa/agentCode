using MedicalAgent.Cases;
using MedicalAgent.Cases.Dto;
using Microsoft.AspNetCore.Mvc;

namespace MedicalAgent.Controllers;

[ApiController]
[Route("api/cases/{caseId:guid}/agent")]
public sealed class AgentSessionsController : ControllerBase
{
    private readonly AgentSessionService _sessionService;

    public AgentSessionsController(AgentSessionService sessionService)
    {
        _sessionService = sessionService;
    }

    [HttpPost("runs")]
    public async Task<ActionResult<AgentResponseDto>> RunAsync(
        Guid caseId,
        [FromBody] RunAgentRequest request,
        CancellationToken cancellationToken)
    {
        if (!ModelState.IsValid)
        {
            return ValidationProblem(ModelState);
        }

        var response = await _sessionService.RunAsync(caseId, request, cancellationToken).ConfigureAwait(false);
        return response is null ? NotFound() : Ok(response);
    }
}

