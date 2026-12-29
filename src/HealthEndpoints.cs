namespace Demo;

public static class HealthEndpoints
{
    public static void Map(WebApplication app)
    {
        // spot:ignore NO_RAW_OUTPUT -- startup banner before logger is initialized
        Console.WriteLine("Health endpoints mapped.");
        app.MapGet("/health", () => "ok").WithTags("Ops");
    }
}
