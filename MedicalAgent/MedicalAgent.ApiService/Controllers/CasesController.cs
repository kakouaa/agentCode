using MedicalAgent.ApiService.Cases;
using MedicalAgent.ApiService.Cases.Dto;
using Microsoft.AspNetCore.Mvc;

namespace MedicalAgent.ApiService.Controllers;

[ApiController]
[Route("api/[controller]")]
public sealed class CasesController : ControllerBase
{
    private readonly CaseService _caseService;

    public CasesController(CaseService caseService)
    {
        _caseService = caseService;
    }

    [HttpGet]
    public async Task<ActionResult<IReadOnlyList<CaseSummaryResponse>>> GetAsync(CancellationToken cancellationToken)
    {
        var cases = await _caseService.ListAsync(cancellationToken).ConfigureAwait(false);
        return Ok(cases);
    }

    [HttpGet("{caseId:guid}", Name = "GetCaseById")]
    public async Task<ActionResult<CaseSummaryResponse>> GetByIdAsync(Guid caseId, CancellationToken cancellationToken)
    {
        var item = await _caseService.GetAsync(caseId, cancellationToken).ConfigureAwait(false);
        return item is null ? NotFound() : Ok(item);
    }

    [HttpPost]
    public async Task<ActionResult<CaseSummaryResponse>> CreateAsync(
        [FromBody] CreateCaseRequest request,
        CancellationToken cancellationToken)
    {
        if (!ModelState.IsValid)
        {
            return ValidationProblem(ModelState);
        }

        var created = await _caseService.CreateAsync(request, cancellationToken).ConfigureAwait(false);
        return CreatedAtRoute("GetCaseById", new { caseId = created.Id }, created);
    }
}
