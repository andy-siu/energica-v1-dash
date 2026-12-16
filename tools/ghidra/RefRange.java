import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.symbol.*;
import ghidra.program.model.listing.*;
public class RefRange extends GhidraScript {
  public void run() throws Exception {
    String[] a = getScriptArgs();
    long lo = Long.parseLong(a[0],16), hi = Long.parseLong(a[1],16);
    ReferenceManager rm = currentProgram.getReferenceManager();
    for (long x = lo; x < hi; x += 4) {
      Address t = toAddr(x);
      int n = rm.getReferenceCountTo(t);
      if (n == 0) continue; boolean any=false; for (Reference r : getReferencesTo(t)) if (r.getFromAddress().getOffset() < 0xa0000L) any=true; if(!any) continue;
      StringBuilder sb = new StringBuilder("T " + t + " :");
      for (Reference r : getReferencesTo(t)) {
        Function f = getFunctionContaining(r.getFromAddress());
        if (r.getFromAddress().getOffset() >= 0xa0000L) continue; sb.append(" ").append(r.getFromAddress()).append("(").append(f==null?"?":f.getEntryPoint().toString()).append(")");
      }
      println(sb.toString());
    }
  }
}
