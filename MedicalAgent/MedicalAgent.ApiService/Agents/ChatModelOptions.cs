using System.ComponentModel.DataAnnotations;

namespace MedicalAgent.ApiService.Agents;

public sealed class ChatModelOptions
{
    [Required]
    public string Provider { get; set; } = "AzureOpenAI";

    public string? Endpoint { get; set; }

    public string? Deployment { get; set; }

    public string? Model { get; set; }

    public string? ApiKey { get; set; }

    public bool UseAzureAd { get; set; }
}
