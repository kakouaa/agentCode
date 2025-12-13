using MedicalAgent.ApiService.Cases;
using Microsoft.Agents.AI;
using Microsoft.Agents.AI.Hosting;
using Microsoft.Extensions.AI;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Options;

namespace MedicalAgent.ApiService.Agents;

public static class ServiceCollectionExtensions
{
    public static IServiceCollection AddCaseManagement(this IServiceCollection services)
    {
        services.AddSingleton<CaseRepository>();
        services.AddSingleton<CaseService>();
        services.AddSingleton<AgentSessionService>();
        return services;
    }

    public static WebApplicationBuilder AddClinicalAgentHost(this WebApplicationBuilder builder)
    {
        builder.Services.AddOptions<ClinicalAgentOptions>()
            .Bind(builder.Configuration.GetSection("ClinicalAgent"))
            .ValidateDataAnnotations()
            .Validate(o => o.Model is not null, "ClinicalAgent:Model must be configured.")
            .Validate(o => IsApiKeyConfiguredForProvider(o.Model), "ClinicalAgent:Model:ApiKey must be configured for the selected provider.")
            .ValidateOnStart();

        builder.Services.AddKeyedSingleton<IChatClient>(ClinicalAgentDefaults.ChatClientKey, (sp, _) =>
        {
            var options = sp.GetRequiredService<IOptions<ClinicalAgentOptions>>().Value;
            return ChatClientFactory.Create(options.Model);
        });

        var bootstrapOptions = builder.Configuration
            .GetSection("ClinicalAgent")
            .Get<ClinicalAgentOptions>() ?? new ClinicalAgentOptions();

        builder.AddAIAgent(
                name: bootstrapOptions.Name,
                instructions: bootstrapOptions.Instructions,
                description: bootstrapOptions.Description,
                chatClientServiceKey: ClinicalAgentDefaults.ChatClientKey)
            .WithInMemoryThreadStore();

        return builder;
    }

    private static bool IsApiKeyConfiguredForProvider(ChatModelOptions options)
    {
        if (options is null)
        {
            return false;
        }

        var provider = options.Provider?.Trim().ToLowerInvariant();
        return provider switch
        {
            "qwen" or "dashscope" or "qianwen" => !string.IsNullOrWhiteSpace(options.ApiKey),
            "openai" => !string.IsNullOrWhiteSpace(options.ApiKey),
            _ => true
        };
    }
}
