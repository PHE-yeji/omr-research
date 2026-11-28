package org.audiveris.omr.run;

import java.io.StringReader;
import java.io.StringWriter;
import javax.xml.bind.JAXBContext;
import org.junit.Test;
import static org.junit.Assert.*;

/** Regression for empty glyph run tables saved by scanned scores. */
public class RunTableEmptyRoundTripTest
{
    private void roundTrip (Orientation orientation, int width, int height) throws Exception
    {
        RunTable original = new RunTable(orientation, width, height);
        JAXBContext context = JAXBContext.newInstance(RunTable.class);
        StringWriter xml = new StringWriter();
        context.createMarshaller().marshal(original, xml);
        RunTable restored = (RunTable) context.createUnmarshaller().unmarshal(
                new StringReader(xml.toString()));
        assertEquals(original, restored);
        assertEquals(original.getSize(), restored.getSize());
        assertEquals(0, restored.getWeight());
        // A reloaded empty table must also be serializable again.
        context.createMarshaller().marshal(restored, new StringWriter());
    }

    @Test
    public void zeroWidthVertical () throws Exception
    {
        roundTrip(Orientation.VERTICAL, 0, 20);
    }

    @Test
    public void zeroHeightHorizontal () throws Exception
    {
        roundTrip(Orientation.HORIZONTAL, 20, 0);
    }

    @Test
    public void allocatedEmptySequences () throws Exception
    {
        roundTrip(Orientation.VERTICAL, 2, 20);
    }
}
