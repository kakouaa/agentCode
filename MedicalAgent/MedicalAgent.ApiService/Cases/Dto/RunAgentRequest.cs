using System.ComponentModel.DataAnnotations;

namespace MedicalAgent.ApiService.Cases.Dto;

public sealed class RunAgentRequest
{
    [Required]
    [MinLength(5)]
    public string Prompt { get; set; } = string.Empty;
}
