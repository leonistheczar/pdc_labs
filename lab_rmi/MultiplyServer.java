import java.rmi.Naming;
import java.rmi.RemoteException;
import java.rmi.registry.LocateRegistry;
import java.rmi.server.UnicastRemoteObject;

public class MultiplyServer extends UnicastRemoteObject implements MultiplyIntf {

    public MultiplyServer() throws RemoteException {
        super(0); // avoids the legacy 'rmic' stub generation step
    }

    @Override
    public double multiply(double a, double b) throws RemoteException {
        return a * b;
    }

    public static void main(String[] args) throws Exception {
        System.out.println("RMI server started");

        try {
            LocateRegistry.createRegistry(1099);
            System.out.println("Java RMI registry created.");
        } catch (RemoteException e) {
            System.out.println("Java RMI registry already exists.");
        }

        MultiplyServer obj = new MultiplyServer();
        Naming.rebind("//localhost/MultiplyServer", obj);
        System.out.println("MultiplyServer bound in registry");
        System.out.println("Waiting for remote multiply requests...");
    }
}
