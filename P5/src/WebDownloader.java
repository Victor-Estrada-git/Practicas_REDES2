import org.jsoup.Jsoup;
import org.jsoup.nodes.Document;
import org.jsoup.nodes.Element;
import org.jsoup.select.Elements;
import org.jsoup.HttpStatusException;

import java.io.*;
import java.net.*;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.*;
import java.util.concurrent.*;
import java.util.logging.*;

/**
 * WebDownloader - Descargador de sitios web con exploración recursiva
 * Descarga páginas web completas explorando todos los enlaces internos
 * 
 * @author Alejandro Escalona Estrada
 * @version 3.1
 */
public class WebDownloader {
    
    private static final Logger LOGGER = Logger.getLogger(WebDownloader.class.getName());
    private static final int NUM_THREADS = 5;
    private static final int TIMEOUT_MS = 5000;
    private static final String USER_AGENT = "Mozilla/5.0 (compatible; WebDownloader/3.1)";
    
    private final Set<URL> visitedUrls = Collections.synchronizedSet(new HashSet<>());
    private final Set<URL> urlsToVisit = Collections.synchronizedSet(new HashSet<>());
    private final ExecutorService executorService;
    private final String baseDirectory;
    private final URL baseUrl;
    private final int maxDepth;
    private final Map<URL, Integer> urlDepthMap = Collections.synchronizedMap(new HashMap<>());
    private final RobotsTxtParser robotsParser;
    
    // Estadísticas mejoradas
    private int urlsProhibidas = 0;
    private int urlsNoAccesibles = 0;
    private int urlsConAutenticacion = 0;
    
    /**
     * Constructor del descargador
     * @param baseUrl URL base del sitio a descargar
     * @param baseDirectory Directorio donde se guardará el sitio
     * @param maxDepth Profundidad máxima de exploración (-1 = ilimitado)
     */
    public WebDownloader(URL baseUrl, String baseDirectory, int maxDepth) {
        this.baseUrl = baseUrl;
        this.baseDirectory = baseDirectory;
        this.maxDepth = maxDepth;
        this.executorService = Executors.newFixedThreadPool(NUM_THREADS);
        this.robotsParser = new RobotsTxtParser(baseUrl, USER_AGENT);
        configurarLogger();
    }
    
    /**
     * Configura el sistema de logging
     */
    private void configurarLogger() {
        try {
            FileHandler fileHandler = new FileHandler("webdownloader.log", true);
            fileHandler.setFormatter(new SimpleFormatter());
            LOGGER.addHandler(fileHandler);
            LOGGER.setLevel(Level.INFO);
        } catch (IOException e) {
            System.err.println("No se pudo configurar el logger: " + e.getMessage());
        }
    }
    
    /**
     * Inicia la descarga del sitio web
     */
    public void descargar() {
        long startTime = System.currentTimeMillis();
        
        try {
            LOGGER.info("Iniciando descarga recursiva de: " + baseUrl);
            System.out.println("🔍 Explorando sitio web...\n");
            
            // Cargar robots.txt
            System.out.println("🤖 Verificando robots.txt...");
            robotsParser.cargarRobotsTxt();
            
            crearDirectorio(baseDirectory);
            
            // Agregar URL inicial
            urlsToVisit.add(baseUrl);
            urlDepthMap.put(baseUrl, 0);
            
            // Procesar URLs recursivamente
            procesarUrlsRecursivamente();
            
            // Esperar a que terminen todos los hilos
            executorService.shutdown();
            executorService.awaitTermination(30, TimeUnit.MINUTES);
            
            long endTime = System.currentTimeMillis();
            double segundos = (endTime - startTime) / 1000.0;
            
            LOGGER.info("Descarga completada exitosamente");
            System.out.println("\n✓ Descarga completada");
            System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
            System.out.println("📊 Estadísticas:");
            System.out.println("   • Páginas visitadas: " + visitedUrls.size());
            System.out.println("   • Recursos descargados: " + contarArchivosDescargados());
            System.out.println("   • URLs prohibidas (robots.txt): " + urlsProhibidas);
            System.out.println("   • URLs no accesibles: " + urlsNoAccesibles);
            System.out.println("   • URLs con autenticación: " + urlsConAutenticacion);
            System.out.println("   • Tiempo total: " + String.format("%.2f", segundos) + " segundos");
            System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n");
            
        } catch (Exception e) {
            LOGGER.severe("Error durante la descarga: " + e.getMessage());
            System.err.println("❌ Error: " + e.getMessage());
            e.printStackTrace();
        }
    }
    
    /**
     * Procesa URLs recursivamente hasta que no haya más por visitar
     */
    private void procesarUrlsRecursivamente() {
        int ronda = 1;
        
        while (!urlsToVisit.isEmpty()) {
            List<URL> currentBatch = new ArrayList<>(urlsToVisit);
            urlsToVisit.clear();
            
            System.out.println("📦 Ronda " + ronda + ": Procesando " + currentBatch.size() + " URLs...");
            
            List<Future<?>> futures = new ArrayList<>();
            for (URL url : currentBatch) {
                if (!visitedUrls.contains(url)) {
                    futures.add(executorService.submit(new DownloadTask(url)));
                }
            }
            
            // Esperar a que termine esta ronda
            for (Future<?> future : futures) {
                try {
                    future.get();
                } catch (Exception e) {
                    LOGGER.warning("Error en tarea: " + e.getMessage());
                }
            }
            
            ronda++;
            
            // Límite de seguridad para evitar bucles infinitos
            if (ronda > 100) {
                System.out.println("⚠️  Límite de rondas alcanzado (100). Deteniendo...");
                break;
            }
        }
    }
    
    /**
     * Cuenta los archivos descargados en el directorio
     */
    private int contarArchivosDescargados() {
        try {
            return (int) Files.walk(Paths.get(baseDirectory))
                    .filter(Files::isRegularFile)
                    .count();
        } catch (IOException e) {
            return 0;
        }
    }
    
    /**
     * Verifica si una URL es accesible mediante HEAD request
     */
    private boolean esUrlAccesible(URL url) {
        try {
            HttpURLConnection connection = (HttpURLConnection) url.openConnection();
            connection.setRequestMethod("HEAD");
            connection.setConnectTimeout(TIMEOUT_MS);
            connection.setReadTimeout(TIMEOUT_MS);
            connection.setRequestProperty("User-Agent", USER_AGENT);
            connection.setInstanceFollowRedirects(true);
            
            int responseCode = connection.getResponseCode();
            connection.disconnect();
            
            // Verificar códigos de éxito (2xx) o redirección (3xx)
            if (responseCode >= 200 && responseCode < 400) {
                return true;
            } else if (responseCode == 401 || responseCode == 403) {
                if (responseCode == 401) {
                    urlsConAutenticacion++;
                    LOGGER.info("Requiere autenticación (401): " + url);
                } else {
                    urlsProhibidas++;
                    LOGGER.info("Acceso prohibido (403): " + url);
                }
                return false;
            }
            
            urlsNoAccesibles++;
            LOGGER.warning("HTTP " + responseCode + ": " + url);
            return false;
            
        } catch (IOException e) {
            urlsNoAccesibles++;
            LOGGER.warning("No se puede acceder a: " + url + " - " + e.getMessage());
            return false;
        }
    }
    
    /**
     * Detecta si una página requiere autenticación
     */
    private boolean requiereAutenticacion(Document html) {
        // Buscar formularios de login
        Elements loginForms = html.select("form[action*='login'], form[action*='signin'], form[action*='auth']");
        if (!loginForms.isEmpty()) {
            LOGGER.info("Formulario de autenticación detectado en la página");
            return true;
        }
        
        // Buscar campos de contraseña
        Elements passwordInputs = html.select("input[type='password']");
        if (!passwordInputs.isEmpty()) {
            LOGGER.info("Campo de contraseña detectado en la página");
            return true;
        }
        
        // Buscar redirecciones a login
        Elements metaRefresh = html.select("meta[http-equiv='refresh']");
        for (Element meta : metaRefresh) {
            String content = meta.attr("content").toLowerCase();
            if (content.contains("login") || content.contains("signin") || content.contains("auth")) {
                LOGGER.info("Redirección a página de autenticación detectada");
                return true;
            }
        }
        
        return false;
    }
    
    /**
     * Descarga la página principal (index.html)
     */
    private void descargarPagina(URL url, int depth) throws IOException {
        // Verificar profundidad máxima
        if (maxDepth >= 0 && depth > maxDepth) {
            LOGGER.info("Profundidad máxima alcanzada para: " + url);
            return;
        }
        
        Document html = Jsoup.connect(url.toString())
                .userAgent(USER_AGENT)
                .timeout(TIMEOUT_MS)
                .followRedirects(true)
                .get();
        
        // Verificar si requiere autenticación
        if (requiereAutenticacion(html)) {
            urlsConAutenticacion++;
            LOGGER.warning("Página requiere autenticación: " + url);
            System.out.println("  🔒 " + url.getPath() + " (requiere autenticación)");
            return;
        }
        
        // Construir ruta local
        String path = url.getPath();
        if (path.isEmpty() || path.equals("/")) {
            path = "/index.html";
        } else if (path.endsWith("/")) {
            path = path + "index.html";
        } else if (!path.contains(".")) {
            // Si no tiene extensión, asumimos que es un directorio
            path = path + "/index.html";
        }
        
        path = normalizarRuta(path);
        Path localPath = Paths.get(baseDirectory, path);
        crearDirectorio(localPath.getParent().toString());
        
        // Ajustar rutas en el HTML
        ajustarRutasEnHTML(html);
        
        // Guardar archivo
        try (PrintWriter writer = new PrintWriter(localPath.toFile(), "UTF-8")) {
            writer.print(html.toString());
        }
        
        System.out.println("  ✓ " + url.getPath() + (url.getPath().isEmpty() ? "/" : ""));
        LOGGER.info("Descargado [depth=" + depth + "]: " + url);
        
        // Extraer recursos (imágenes, CSS, JS)
        extraerRecursos(html, url);
        
        // Extraer enlaces internos para visitarlos
        extraerEnlacesInternos(html, url, depth);
    }
    
    /**
     * Ajusta las rutas relativas en el HTML para que funcionen localmente
     */
    private void ajustarRutasEnHTML(Document html) {
        // Imágenes
        Elements images = html.getElementsByTag("img");
        for (Element img : images) {
            String src = img.attr("src");
            if (src.startsWith("/")) {
                img.attr("src", src.substring(1));
            }
        }
        
        // CSS
        Elements links = html.getElementsByTag("link");
        for (Element link : links) {
            String href = link.attr("href");
            if (href.startsWith("/")) {
                link.attr("href", href.substring(1));
            }
        }
        
        // JavaScript
        Elements scripts = html.getElementsByTag("script");
        for (Element script : scripts) {
            String src = script.attr("src");
            if (src.startsWith("/")) {
                script.attr("src", src.substring(1));
            }
        }
    }
    
    /**
     * Extrae todos los recursos (imágenes, CSS, JS) de un documento HTML
     */
    private void extraerRecursos(Document html, URL currentUrl) {
        // Extraer elementos con atributo 'src' (imágenes, scripts)
        Elements srcElements = html.getElementsByAttribute("src");
        procesarElementosRecurso(srcElements, "src", currentUrl);
        
        // Extraer elementos con atributo 'href' y rel='stylesheet' (CSS)
        Elements cssElements = html.select("link[rel=stylesheet]");
        procesarElementosRecurso(cssElements, "href", currentUrl);
    }
    
    /**
     * Extrae enlaces internos para navegación recursiva
     */
    private void extraerEnlacesInternos(Document html, URL currentUrl, int currentDepth) {
        Elements enlaces = html.select("a[href]");
        
        for (Element enlace : enlaces) {
            String href = enlace.attr("href");
            URL urlEnlace = construirUrlAbsoluta(currentUrl, href);
            
            if (urlEnlace != null && esUrlInterna(urlEnlace) && !visitedUrls.contains(urlEnlace)) {
                // Solo agregar si es HTML (página navegable)
                if (esPaginaHTML(urlEnlace.getPath())) {
                    // Verificar robots.txt
                    if (!robotsParser.estaPermitido(urlEnlace.getPath())) {
                        urlsProhibidas++;
                        LOGGER.info("URL bloqueada por robots.txt: " + urlEnlace);
                        continue;
                    }
                    
                    urlsToVisit.add(urlEnlace);
                    urlDepthMap.put(urlEnlace, currentDepth + 1);
                    LOGGER.fine("Enlace interno encontrado: " + urlEnlace);
                }
            }
        }
    }
    
    /**
     * Verifica si una URL es interna al dominio base
     */
    private boolean esUrlInterna(URL url) {
        return url.getHost().equals(baseUrl.getHost());
    }
    
    /**
     * Determina si una ruta corresponde a una página HTML navegable
     */
    private boolean esPaginaHTML(String path) {
        if (path == null || path.isEmpty()) return true;
        
        String lower = path.toLowerCase();
        
        // Es HTML si termina en .html, .htm o no tiene extensión (directorio)
        if (lower.endsWith(".html") || lower.endsWith(".htm") || lower.endsWith("/")) {
            return true;
        }
        
        // Si no tiene punto, probablemente es un directorio o página sin extensión
        if (!path.contains(".") || path.endsWith("/")) {
            return true;
        }
        
        // Si tiene extensión que no es HTML, no es página navegable
        return false;
    }
    
    /**
     * Procesa elementos HTML y extrae sus URLs de recursos
     */
    private void procesarElementosRecurso(Elements elements, String atributo, URL baseUrl) {
        for (Element element : elements) {
            String urlStr = element.attr(atributo);
            URL url = construirUrlAbsoluta(baseUrl, urlStr);
            
            if (url != null && !visitedUrls.contains(url)) {
                visitedUrls.add(url);
                executorService.submit(() -> {
                    try {
                        descargarArchivoBinario(url, Paths.get(baseDirectory, normalizarRuta(url.getPath())));
                    } catch (Exception e) {
                        LOGGER.warning("Error al descargar recurso: " + url);
                    }
                });
            }
        }
    }
    
    /**
     * Construye una URL absoluta a partir de una URL base y una relativa
     */
    private URL construirUrlAbsoluta(URL base, String urlRelativa) {
        if (urlRelativa == null || urlRelativa.isEmpty()) return null;
        if (urlRelativa.startsWith("//")) return null;
        if (urlRelativa.startsWith("#")) return null;
        if (urlRelativa.startsWith("?")) return null;
        if (urlRelativa.startsWith("mailto:")) return null;
        if (urlRelativa.startsWith("javascript:")) return null;
        if (urlRelativa.startsWith("tel:")) return null;
        
        try {
            // Si ya es una URL completa
            if (urlRelativa.startsWith("http://") || urlRelativa.startsWith("https://")) {
                URL url = new URL(urlRelativa);
                // Solo procesar URLs del mismo dominio
                if (!url.getHost().equals(base.getHost())) {
                    return null;
                }
                return url;
            }
            
            // Normalizar ruta relativa
            if (urlRelativa.startsWith("./")) {
                urlRelativa = urlRelativa.substring(2);
            }
            
            if (urlRelativa.startsWith("../")) {
                return null; // No subir directorios por seguridad
            }
            
            // Construir URL absoluta
            if (urlRelativa.startsWith("/")) {
                return new URL(base.getProtocol(), base.getHost(), base.getPort(), urlRelativa);
            } else {
                String path = base.getPath();
                if (!path.endsWith("/")) {
                    path = path.substring(0, path.lastIndexOf('/') + 1);
                }
                return new URL(base.getProtocol(), base.getHost(), base.getPort(), path + urlRelativa);
            }
            
        } catch (MalformedURLException e) {
            LOGGER.warning("URL mal formada: " + urlRelativa);
            return null;
        }
    }
    
    /**
     * Tarea de descarga que se ejecuta en un hilo separado
     */
    private class DownloadTask implements Runnable {
        private final URL url;
        
        public DownloadTask(URL url) {
            this.url = url;
        }
        
        @Override
        public void run() {
            try {
                if (visitedUrls.contains(url)) {
                    return; // Ya visitada
                }
                
                // Verificar robots.txt
                if (!robotsParser.estaPermitido(url.getPath())) {
                    urlsProhibidas++;
                    LOGGER.info("URL bloqueada por robots.txt: " + url);
                    return;
                }
                
                // Verificación previa de accesibilidad
                if (!esUrlAccesible(url)) {
                    LOGGER.warning("URL no accesible: " + url);
                    return;
                }
                
                visitedUrls.add(url);
                int depth = urlDepthMap.getOrDefault(url, 0);
                
                // Si es una página HTML, descargarla y explorar enlaces
                if (esPaginaHTML(url.getPath())) {
                    descargarPagina(url, depth);
                } else {
                    // Si es un recurso (imagen, etc), solo descargarlo
                    String path = normalizarRuta(url.getPath());
                    Path localPath = Paths.get(baseDirectory, path);
                    descargarArchivoBinario(url, localPath);
                }
                
            } catch (HttpStatusException e) {
                if (e.getStatusCode() == 403) {
                    urlsProhibidas++;
                    LOGGER.warning("Acceso prohibido (403): " + url);
                } else if (e.getStatusCode() == 401) {
                    urlsConAutenticacion++;
                    LOGGER.warning("Requiere autenticación (401): " + url);
                } else {
                    urlsNoAccesibles++;
                    LOGGER.warning("HTTP " + e.getStatusCode() + ": " + url);
                }
            } catch (Exception e) {
                LOGGER.warning("Error al procesar " + url + ": " + e.getMessage());
            }
        }
    }
    
    /**
     * Descarga un archivo binario (imagen, PDF, etc.)
     */
    private void descargarArchivoBinario(URL url, Path localPath) {
        try {
            crearDirectorio(localPath.getParent().toString());
            
            try (InputStream in = url.openStream();
                 OutputStream out = new FileOutputStream(localPath.toFile())) {
                
                byte[] buffer = new byte[8192];
                int bytesRead;
                while ((bytesRead = in.read(buffer)) != -1) {
                    out.write(buffer, 0, bytesRead);
                }
            }
            
            LOGGER.info("Recurso descargado: " + url);
            
        } catch (IOException e) {
            LOGGER.warning("Error al descargar recurso: " + url);
        }
    }
    
    /**
     * Crea un directorio si no existe
     */
    private void crearDirectorio(String directorio) throws IOException {
        Path path = Paths.get(directorio);
        if (!Files.exists(path)) {
            Files.createDirectories(path);
            LOGGER.fine("Directorio creado: " + directorio);
        }
    }
    
    /**
     * Normaliza una ruta para que sea compatible con Windows
     */
    private String normalizarRuta(String ruta) {
        if (ruta == null || ruta.isEmpty()) {
            return ruta;
        }
        
        // Remover caracteres inválidos en Windows
        ruta = ruta.replaceAll("[<>:\"|?*]", "_");
        
        // Asegurar que no comience con barra invertida
        if (ruta.startsWith("\\")) {
            ruta = ruta.substring(1);
        }
        
        // Remover barra inicial para rutas relativas
        if (ruta.startsWith("/")) {
            ruta = ruta.substring(1);
        }
        
        return ruta;
    }
    
    /**
     * Clase interna para parsear robots.txt
     */
    private static class RobotsTxtParser {
        private final URL baseUrl;
        private final String userAgent;
        private final List<String> disallowedPaths = new ArrayList<>();
        private final List<String> allowedPaths = new ArrayList<>();
        private boolean hayRobotsTxt = false;
        
        public RobotsTxtParser(URL baseUrl, String userAgent) {
            this.baseUrl = baseUrl;
            this.userAgent = userAgent;
        }
        
        public void cargarRobotsTxt() {
            try {
                URL robotsUrl = new URL(baseUrl.getProtocol(), baseUrl.getHost(), baseUrl.getPort(), "/robots.txt");
                
                HttpURLConnection connection = (HttpURLConnection) robotsUrl.openConnection();
                connection.setRequestMethod("GET");
                connection.setConnectTimeout(TIMEOUT_MS);
                connection.setReadTimeout(TIMEOUT_MS);
                connection.setRequestProperty("User-Agent", userAgent);
                
                if (connection.getResponseCode() == 200) {
                    hayRobotsTxt = true;
                    
                    try (BufferedReader reader = new BufferedReader(
                            new InputStreamReader(connection.getInputStream()))) {
                        
                        boolean aplicaANuestroAgent = false;
                        String linea;
                        
                        while ((linea = reader.readLine()) != null) {
                            linea = linea.trim();
                            
                            if (linea.isEmpty() || linea.startsWith("#")) {
                                continue;
                            }
                            
                            if (linea.toLowerCase().startsWith("user-agent:")) {
                                String agent = linea.substring(11).trim();
                                aplicaANuestroAgent = agent.equals("*") || 
                                                     userAgent.toLowerCase().contains(agent.toLowerCase());
                            } else if (aplicaANuestroAgent) {
                                if (linea.toLowerCase().startsWith("disallow:")) {
                                    String path = linea.substring(9).trim();
                                    if (!path.isEmpty()) {
                                        disallowedPaths.add(path);
                                    }
                                } else if (linea.toLowerCase().startsWith("allow:")) {
                                    String path = linea.substring(6).trim();
                                    if (!path.isEmpty()) {
                                        allowedPaths.add(path);
                                    }
                                }
                            }
                        }
                    }
                    
                    LOGGER.info("robots.txt cargado: " + disallowedPaths.size() + " reglas disallow, " + 
                               allowedPaths.size() + " reglas allow");
                    System.out.println("   ✓ robots.txt encontrado (" + disallowedPaths.size() + " restricciones)");
                } else {
                    System.out.println("   ℹ No se encontró robots.txt (asumiendo acceso libre)");
                }
                
                connection.disconnect();
                
            } catch (IOException e) {
                LOGGER.info("No se pudo cargar robots.txt: " + e.getMessage());
                System.out.println("   ℹ No se pudo acceder a robots.txt (asumiendo acceso libre)");
            }
        }
        
        public boolean estaPermitido(String path) {
            if (!hayRobotsTxt) {
                return true; // Si no hay robots.txt, permitir todo
            }
            
            if (path == null || path.isEmpty()) {
                path = "/";
            }
            
            // Primero verificar reglas Allow (tienen prioridad)
            for (String allowPath : allowedPaths) {
                if (path.startsWith(allowPath)) {
                    return true;
                }
            }
            
            // Luego verificar reglas Disallow
            for (String disallowPath : disallowedPaths) {
                if (disallowPath.equals("/")) {
                    return false; // Todo está bloqueado
                }
                
                if (path.startsWith(disallowPath)) {
                    return false;
                }
            }
            
            return true; // Por defecto, permitir
        }
    }
    
    /**
     * Método principal
     */
    public static void main(String[] args) {
        Scanner scanner = new Scanner(System.in);
        
        System.out.println("╔════════════════════════════════════════╗");
        System.out.println("║     WebDownloader v3.1 MEJORADO        ║");
        System.out.println("║   Con Verificación de Accesibilidad    ║");
        System.out.println("╚════════════════════════════════════════╝\n");
        
        try {
            // Solicitar directorio de destino
            System.out.print("📁 Directorio de destino: ");
            String directorio = scanner.nextLine().trim();
            
            if (directorio.isEmpty()) {
                System.err.println("❌ Error: Debe especificar un directorio");
                return;
            }
            
            // Solicitar URL
            System.out.print("🌐 URL del sitio web: ");
            String urlStr = scanner.nextLine().trim();
            
            if (!urlStr.startsWith("http://") && !urlStr.startsWith("https://")) {
                System.err.println("❌ Error: La URL debe comenzar con http:// o https://");
                return;
            }
            
            if (!urlStr.endsWith("/")) {
                urlStr += "/";
            }
            
            URL url = new URL(urlStr);
            
            // Solicitar profundidad máxima
            System.out.print("🔢 Profundidad máxima (-1 para ilimitado, recomendado: 3): ");
            String profundidadStr = scanner.nextLine().trim();
            int profundidad = profundidadStr.isEmpty() ? 3 : Integer.parseInt(profundidadStr);
            
            // Confirmar descarga
            System.out.println("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
            System.out.println("⚙️  Configuración:");
            System.out.println("   • URL: " + url);
            System.out.println("   • Destino: " + directorio);
            System.out.println("   • Profundidad: " + (profundidad < 0 ? "Ilimitada" : profundidad));
            System.out.println("   • Hilos: " + NUM_THREADS);
            System.out.println("   • Verificación de acceso: ✓ Activada");
            System.out.println("   • Respeto a robots.txt: ✓ Activado");
            System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
            System.out.print("\n¿Iniciar descarga recursiva? (s/n): ");
            
            String confirmacion = scanner.nextLine().trim().toLowerCase();
            if (!confirmacion.equals("s") && !confirmacion.equals("si") && !confirmacion.equals("y") && !confirmacion.equals("yes")) {
                System.out.println("❌ Descarga cancelada");
                return;
            }
            
            // Iniciar descarga
            System.out.println("\n🚀 Iniciando descarga recursiva...\n");
            WebDownloader downloader = new WebDownloader(url, directorio, profundidad);
            downloader.descargar();
            
        } catch (NumberFormatException e) {
            System.err.println("❌ Error: La profundidad debe ser un número");
        } catch (MalformedURLException e) {
            System.err.println("❌ Error: URL inválida - " + e.getMessage());
        } catch (Exception e) {
            System.err.println("❌ Error: " + e.getMessage());
            e.printStackTrace();
        } finally {
            scanner.close();
        }
    }
}