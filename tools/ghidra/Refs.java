// dumps functions that reference the given addresses
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.symbol.*;
import ghidra.program.model.listing.*;
public class Refs extends GhidraScript {
  public void run() throws Exception {
    String[] args = getScriptArgs();
    for (String s : args) {
      Address a = toAddr(Long.parseLong(s,16));
      println("== refs to " + a);
      for (Reference r : getReferencesTo(a)) {
        Function f = getFunctionContaining(r.getFromAddress());
        println("  " + r.getFromAddress() + " " + r.getReferenceType() + " in " + (f==null?"?":f.getName()+"@"+f.getEntryPoint()));
      }
    }
  }
}
