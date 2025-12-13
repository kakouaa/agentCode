using System.ComponentModel.DataAnnotations;

namespace MedicalAgent.ApiService.Agents;

public sealed class ClinicalAgentOptions
{
    [Required]
    [MinLength(3)]
    public string Name { get; set; } = ClinicalAgentDefaults.AgentName;

    public string? Description { get; set; } = "AI assistant that helps clinicians triage and summarize patient encounters.";

    [Required]
    [MinLength(10)]
    public string Instructions { get; set; } =
        "You are a medical assistant that collects symptoms, highlights risk factors, and returns structured triage notes.";

    [Required]
    public ChatModelOptions Model { get; set; } = new();
}
