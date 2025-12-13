var builder = DistributedApplication.CreateBuilder(args);

var apiService = builder.AddProject<Projects.MedicalAgent_ApiService>("apiservice");

builder.AddProject<Projects.MedicalAgent_Web>("webfrontend")
    .WithExternalHttpEndpoints()
    .WithReference(apiService)
    .WaitFor(apiService);

builder.Build().Run();
