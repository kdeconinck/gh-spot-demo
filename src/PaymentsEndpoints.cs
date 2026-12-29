using System.Diagnostics;
using System.Diagnostics.CodeAnalysis;

namespace Demo;

public static class PaymentsEndpoints
{
    [SuppressMessage("Design", "CA1031", Justification = "")]
    public static void Map(WebApplication app)
    {
        Debug.WriteLine($"payment-init-{DateTime.Now}");
        app.MapGet("/health", CheckPayments).WithTags("Payments");
    }

    private static string CheckPayments() => "ok";
}
