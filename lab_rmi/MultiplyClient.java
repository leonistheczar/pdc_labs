import java.rmi.Naming;

public class MultiplyClient {

    public static void main(String[] args) throws Exception {
        double a;
        double b;

        if (args.length >= 2) {
            a = Double.parseDouble(args[0]);
            b = Double.parseDouble(args[1]);
        } else {
            a = 12.5;
            b = 4.0;
            System.out.println("Usage: java MultiplyClient <num1> <num2>");
            System.out.println("Using default values: " + a + " and " + b);
        }

        MultiplyIntf obj = (MultiplyIntf) Naming.lookup("//localhost/MultiplyServer");
        double result = obj.multiply(a, b);

        System.out.println(a + " x " + b + " = " + result);
    }
}
