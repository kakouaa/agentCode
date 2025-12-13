using System.ClientModel;
using Azure;
using Azure.AI.OpenAI;
using Azure.Identity;
using Microsoft.Extensions.AI;
using OpenAI;

namespace MedicalAgent.Agents;

internal static class ChatClientFactory
{
    public static IChatClient Create(ChatModelOptions options)
    {
        ArgumentNullException.ThrowIfNull(options);

        return options.Provider?.Trim().ToLowerInvariant() switch
        {
            "azureopenai" => CreateAzureOpenAiClient(options),
            "openai" => CreateOpenAiClient(options),
            "qwen" or "dashscope" or "qianwen" => CreateQwenClient(options),
            _ => throw new InvalidOperationException($"Unsupported chat provider '{options.Provider}'. Expected 'AzureOpenAI', 'OpenAI', or 'Qwen'.")
        };
    }

    private static IChatClient CreateAzureOpenAiClient(ChatModelOptions options)
    {
        if (string.IsNullOrWhiteSpace(options.Endpoint))
        {
            throw new InvalidOperationException("ClinicalAgent:Model:Endpoint must be configured for Azure OpenAI.");
        }

        var deployment = options.Deployment ?? options.Model;
        if (string.IsNullOrWhiteSpace(deployment))
        {
            throw new InvalidOperationException("ClinicalAgent:Model:Deployment must be configured for Azure OpenAI.");
        }

        AzureOpenAIClient client = !string.IsNullOrWhiteSpace(options.ApiKey) && !options.UseAzureAd
            ? new AzureOpenAIClient(new Uri(options.Endpoint), new AzureKeyCredential(options.ApiKey))
            : new AzureOpenAIClient(new Uri(options.Endpoint), new DefaultAzureCredential());

        return client.GetChatClient(deployment).AsIChatClient();
    }

    private static IChatClient CreateOpenAiClient(ChatModelOptions options)
    {
        if (string.IsNullOrWhiteSpace(options.ApiKey))
        {
            throw new InvalidOperationException("ClinicalAgent:Model:ApiKey must be provided for OpenAI.");
        }

        var model = options.Model ?? options.Deployment;
        if (string.IsNullOrWhiteSpace(model))
        {
            throw new InvalidOperationException("ClinicalAgent:Model:Model must be provided for OpenAI.");
        }

        OpenAIClient client = string.IsNullOrWhiteSpace(options.Endpoint)
            ? new OpenAIClient(new ApiKeyCredential(options.ApiKey))
            : new OpenAIClient(new ApiKeyCredential(options.ApiKey), new OpenAIClientOptions
            {
                Endpoint = new Uri(options.Endpoint)
            });

        return client.GetChatClient(model).AsIChatClient();
    }

    private static IChatClient CreateQwenClient(ChatModelOptions options)
    {
        if (string.IsNullOrWhiteSpace(options.ApiKey))
        {
            throw new InvalidOperationException("ClinicalAgent:Model:ApiKey must be provided for Qwen (DashScope).");
        }

        var model = options.Model ?? options.Deployment ?? "qwen-plus";
        var endpoint = string.IsNullOrWhiteSpace(options.Endpoint)
            ? "https://dashscope.aliyuncs.com/compatible-mode/v1"
            : options.Endpoint;

        var client = new OpenAIClient(new ApiKeyCredential(options.ApiKey), new OpenAIClientOptions
        {
            Endpoint = new Uri(endpoint)
        });

        return client.GetChatClient(model).AsIChatClient();
    }
}

