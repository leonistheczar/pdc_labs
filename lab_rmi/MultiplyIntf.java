import java.rmi.Remote;
import java.rmi.RemoteException;

public interface MultiplyIntf extends Remote {
    double multiply(double a, double b) throws RemoteException;
}
