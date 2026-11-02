import java.io.*;
import java.nio.charset.StandardCharsets;
import javax.xml.XMLConstants;
import javax.xml.parsers.*;
import javax.xml.stream.*;
import javax.xml.transform.*;
import javax.xml.transform.dom.DOMSource;
import javax.xml.transform.stream.StreamResult;
import javax.xml.xpath.*;
import org.w3c.dom.*;
import org.xml.sax.InputSource;
import org.xml.sax.helpers.DefaultHandler;
import org.apache.logging.log4j.core.LoggerContext;
import org.apache.logging.log4j.core.config.ConfigurationSource;
import org.apache.logging.log4j.core.config.xml.XmlConfiguration;

/** Bounded XML/logging integration. No remote entity, file appender or JNDI. */
public final class XmlRuntimeProbe {
    static int checks;
    static void require(boolean value) {
        ++checks;
        if (!value) throw new AssertionError("XML runtime fixture");
    }
    static ByteArrayInputStream input(String text) {
        return new ByteArrayInputStream(text.getBytes(StandardCharsets.UTF_8));
    }
    public static int run() throws Exception {
        checks = 0;
        require(DocumentBuilderFactory.class.getClassLoader() == null);
        require(org.xml.sax.SAXException.class.getModule().getName().equals("java.xml"));
        DocumentBuilderFactory factory = DocumentBuilderFactory.newDefaultInstance();
        factory.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, true);
        factory.setAttribute(XMLConstants.ACCESS_EXTERNAL_DTD, "");
        factory.setAttribute(XMLConstants.ACCESS_EXTERNAL_SCHEMA, "");
        factory.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
        DocumentBuilder builder = factory.newDocumentBuilder();
        Document document = builder.parse(input("<game version='1.20.1'><name>PS4 &amp; Java</name></game>"));
        require(document.getDocumentElement().getNodeName().equals("game"));
        require(document.getDocumentElement().getAttribute("version").equals("1.20.1"));
        require(document.getElementsByTagName("name").item(0).getTextContent().equals("PS4 & Java"));
        require(XPathFactory.newDefaultInstance().newXPath().evaluate("/game/@version", document).equals("1.20.1"));
        TransformerFactory transformers = TransformerFactory.newDefaultInstance();
        transformers.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, true);
        transformers.setAttribute(XMLConstants.ACCESS_EXTERNAL_DTD, "");
        transformers.setAttribute(XMLConstants.ACCESS_EXTERNAL_STYLESHEET, "");
        StringWriter text = new StringWriter();
        transformers.newTransformer().transform(new DOMSource(document), new StreamResult(text));
        require(text.toString().contains("PS4 &amp; Java"));
        final int[] elements = {0};
        SAXParserFactory sax = SAXParserFactory.newDefaultInstance();
        sax.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, true);
        sax.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
        sax.newSAXParser().parse(input("<a><b/></a>"), new DefaultHandler() {
            public void startElement(String uri, String local, String q, org.xml.sax.Attributes at) { ++elements[0]; }
        });
        require(elements[0] == 2);
        XMLInputFactory stream = XMLInputFactory.newDefaultFactory();
        stream.setProperty(XMLInputFactory.SUPPORT_DTD, false);
        stream.setProperty("javax.xml.stream.isSupportingExternalEntities", false);
        XMLStreamReader reader = stream.createXMLStreamReader(input("<x>42</x>"));
        try {
            require(reader.nextTag() == XMLStreamConstants.START_ELEMENT);
            require(reader.getElementText().equals("42"));
        } finally { reader.close(); }
        // Explicitly exercise the factory whose class verification failed on PS4.
        // Use a private context, no appenders and only an in-memory source.
        LoggerContext context = new LoggerContext("ps4java.xml.fixture");
        try {
            ConfigurationSource source = new ConfigurationSource(input(
                "<Configuration name='ps4java.xml.fixture' status='OFF'><Loggers><Root level='error'/></Loggers></Configuration>"));
            XmlConfiguration configuration = new XmlConfiguration(context, source);
            context.start(configuration);
            require(context.isStarted());
            require(context.getConfiguration() == configuration);
            require(configuration.getName().equals("ps4java.xml.fixture"));
            require(configuration.getRootLogger().getLevel().name().equals("ERROR"));
            require(context.getLogger("ps4java.xml.check").getName().equals("ps4java.xml.check"));
        } finally { context.stop(); }
        require(context.isStopped());
        return checks;
    }
    public static void main(String[] args) throws Exception {
        int result = run();
        if (result != 16) throw new AssertionError("XML check count " + result);
        System.out.println("XML_RESULT " + result);
    }
}
