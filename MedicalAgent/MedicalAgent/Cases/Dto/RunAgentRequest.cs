using System.ComponentModel.DataAnnotations;

namespace MedicalAgent.Cases.Dto;

public sealed class RunAgentRequest
{
    [Required]
    [MinLength(5)]
    public string Prompt { get; set; } = string.Empty;
}

