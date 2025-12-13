using System.ComponentModel.DataAnnotations;

namespace MedicalAgent.ApiService.Cases.Dto;

public sealed class CreateCaseRequest
{
    [Required]
    [MinLength(2)]
    public string PatientName { get; set; } = string.Empty;

    [Range(0, 120)]
    public int Age { get; set; }

    public string? Gender { get; set; }

    [Required]
    [MinLength(5)]
    public string ChiefComplaint { get; set; } = string.Empty;

    public List<string> ReportedSymptoms { get; set; } = [];
}
