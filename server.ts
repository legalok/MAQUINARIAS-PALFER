import express from "express";
import path from "path";
import fs from "fs";
import multer from "multer";

const app = express();
const PORT = 3000;
const CONFIG_PATH = path.join(process.cwd(), "site-content.json");
const PUBLIC_DIR = path.join(process.cwd(), "public");

// Setup multer for file uploads
const storage = multer.diskStorage({
  destination: (req, file, cb) => {
    cb(null, PUBLIC_DIR);
  },
  filename: (req, file, cb) => {
    // Preserve original filename or sanitize
    const cleanName = file.originalname.replace(/[^a-zA-Z0-9.\-_]/g, "_");
    cb(null, cleanName);
  }
});
const upload = multer({ storage });

async function startServer() {
  app.use(express.json());

  // Ensure public exists at startup - wrap in try/catch for environments with restricted write access
  try {
    if (!fs.existsSync(PUBLIC_DIR)) {
      fs.mkdirSync(PUBLIC_DIR, { recursive: true });
      console.log(`Created directory: ${PUBLIC_DIR}`);
    }
  } catch (error) {
    console.warn(`Warning: Could not ensure directory ${PUBLIC_DIR} exists. Uploads might fail.`, error);
  }

  // Middleware to handle /public/ prefix in URLs
  app.use((req, res, next) => {
    if (req.url.startsWith('/public/')) {
      req.url = req.url.replace('/public/', '/');
    }
    next();
  });

  // API: Get current config
  app.get("/api/config", (req, res) => {
    if (!fs.existsSync(CONFIG_PATH)) {
      return res.status(404).json({ error: "Config not found" });
    }
    const config = JSON.parse(fs.readFileSync(CONFIG_PATH, "utf-8"));
    res.json(config);
  });

  // API: Save config
  app.post("/api/config", (req, res) => {
    try {
      const config = req.body;
      fs.writeFileSync(CONFIG_PATH, JSON.stringify(config, null, 2));
      res.json({ success: true });
    } catch (error) {
      console.error("Error saving config:", error);
      res.status(500).json({ error: "Failed to save config" });
    }
  });

  // API: Upload media
  app.post("/api/upload", upload.single("file"), (req, res) => {
    if (!req.file) {
      return res.status(400).json({ error: "No file uploaded" });
    }
    res.json({ filename: req.file.filename });
  });

  // API: Delete media
  app.delete("/api/media/:filename", (req, res) => {
    const filename = req.params.filename;
    const filePath = path.join(PUBLIC_DIR, filename);
    if (fs.existsSync(filePath)) {
      fs.unlinkSync(filePath);
      res.json({ success: true });
    } else {
      res.status(404).json({ error: "File not found" });
    }
  });

  // API: List available media in public
  app.get("/api/media", (req, res) => {
    try {
      if (!fs.existsSync(PUBLIC_DIR)) {
        return res.json([]);
      }
      const files = fs.readdirSync(PUBLIC_DIR).filter(f => 
        f.endsWith(".mp4") || f.endsWith(".jpg") || f.endsWith(".jpeg") || f.endsWith(".png") || f.endsWith(".webp")
      );
      res.json(files);
    } catch (e) {
      res.json([]);
    }
  });

  // Case-insensitive middleware for media files - Move outside to be more robust
  const mediaExts = ['.mp4', '.jpg', '.jpeg', '.png', '.webp'];
  app.use((req, res, next) => {
    if (req.method !== 'GET') return next();
    
    const ext = path.extname(req.path).toLowerCase();
    if (!mediaExts.includes(ext)) return next();

    const basename = path.basename(decodeURIComponent(req.path));
    const distPath = path.join(process.cwd(), "dist");
    const searchDirs = [PUBLIC_DIR, distPath];
    
    for (const dir of searchDirs) {
      if (!fs.existsSync(dir)) continue;
      try {
        const files = fs.readdirSync(dir);
        const match = files.find(f => f.toLowerCase() === basename.toLowerCase());
        if (match) {
          // If match found, serve it directly to avoid case sensitivity issues on Linux
          return res.sendFile(path.join(dir, match));
        }
      } catch (e) {}
    }
    next();
  });

  // API: Health Check (Critical for deployment verification)
  app.get("/api/health", (req, res) => {
    res.json({ status: "ok", mode: process.env.NODE_ENV });
  });

  // Vite integration
  const distPath = path.resolve(process.cwd(), "dist");
  const distIndex = path.join(distPath, "index.html");
  const isProduction = process.env.NODE_ENV === "production" || fs.existsSync(distIndex);

  if (!isProduction) {
    console.log("Starting in Development mode...");
    try {
      const { createServer: createViteServer } = await import("vite");
      const vite = await createViteServer({
        server: { middlewareMode: true },
        appType: "spa",
      });
      app.use(vite.middlewares);
    } catch (e) {
      console.warn("Vite not found, falling back to static serving.");
      serveStatic();
    }
  } else {
    console.log("Starting in Production mode...");
    serveStatic();
  }

  function serveStatic() {
    const distPath = path.resolve(process.cwd(), "dist");
    const PUBLIC_DIR = path.resolve(process.cwd(), "public");
    const distIndex = path.join(distPath, "index.html");

    console.log(`[Server] Configuring static routes. Dist: ${distPath}, Public: ${PUBLIC_DIR}`);
    
    // Serve static files first
    app.use(express.static(distPath, { index: false }));
    app.use(express.static(PUBLIC_DIR, { index: false }));
    
    // Catch-all route to serve index.html for SPA
    // In Express 5, the standard catch-all for all methods/paths is *all
    app.get("*all", (req, res, next) => {
      // If it's an API request that didn't match anything, return 404
      if (req.path.startsWith('/api/')) {
        return res.status(404).json({ error: "API route not found" });
      }

      // Avoid infinite loops for missing static assets (files with extensions)
      if (req.path.includes('.') && !req.path.endsWith('.html')) {
        return res.status(404).send("Asset not found");
      }

      if (fs.existsSync(distIndex)) {
        res.setHeader('Cache-Control', 'no-store, no-cache, must-revalidate, proxy-revalidate');
        res.setHeader('Content-Type', 'text/html');
        return res.sendFile(distIndex);
      } else {
        console.error(`[Server] FATAL: index.html not found in ${distPath}`);
        return res.status(503).send("Service Initializing... Please refresh in a few seconds.");
      }
    });
  }

  app.listen(PORT, "0.0.0.0", () => {
    console.log(`Server started on port ${PORT}`);
    console.log(`Mode: ${isProduction ? 'Production' : 'Development'}`);
    console.log(`Public dir: ${PUBLIC_DIR}`);
    console.log(`Dist path: ${distPath}`);
  });
}

startServer().catch(err => {
  console.error("FATAL: Failed to start server:", err);
  process.exit(1);
});
