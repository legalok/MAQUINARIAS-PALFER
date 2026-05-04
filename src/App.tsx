import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import Hero from './components/Hero';
import { 
  Coffee, 
  Settings, 
  Zap, 
  ChevronRight, 
  Menu, 
  X, 
  Droplet, 
  Wind,
  ShieldCheck,
  Globe,
  ArrowRight,
  ChevronDown
} from 'lucide-react';

const LANGUAGES = [
  { code: 'ES', label: 'Español', flag: '🇨🇴', name: 'Colombia' },
  { code: 'EN', label: 'English', flag: '🇺🇸', name: 'USA' },
  { code: 'BR', label: 'Português', flag: '🇧🇷', name: 'Brasil' },
  { code: 'DE', label: 'Deutsch', flag: '🇩🇪', name: 'Germany' },
  { code: 'FR', label: 'Français', flag: '🇫🇷', name: 'France' },
  { code: 'IT', label: 'Italiano', flag: '🇮🇹', name: 'Italy' },
  { code: 'JP', label: '日本語', flag: '🇯🇵', name: 'Japan' },
  { code: 'CN', label: '中文', flag: '🇨🇳', name: 'China' },
  { code: 'MX', label: 'Español', flag: '🇲🇽', name: 'México' },
  { code: 'UK', label: 'English', flag: '🇬🇧', name: 'United Kingdom' },
  { code: 'AE', label: 'العربية', flag: '🇦🇪', name: 'UAE' },
  { code: 'KR', label: '한국어', flag: '🇰🇷', name: 'South Korea' },
  { code: 'VN', label: 'Tiếng Việt', flag: '🇻🇳', name: 'Vietnam' },
  { code: 'ET', label: 'አማርኛ', flag: '🇪🇹', name: 'Ethiopia' },
  { code: 'CA', label: 'English/Français', flag: '🇨🇦', name: 'Canada' },
  { code: 'ES', label: 'Español', flag: '🇪🇸', name: 'España' },
  { code: 'CH', label: 'Deutsch/Français', flag: '🇨🇭', name: 'Switzerland' },
];

const LanguageSelector = ({ scrolled }: { scrolled: boolean }) => {
  const [isOpen, setIsOpen] = useState(false);
  const [selected, setSelected] = useState(LANGUAGES[0]);

  return (
    <div className="relative">
      <button 
        onClick={() => setIsOpen(!isOpen)}
        className={`flex items-center space-x-3 px-5 py-2.5 rounded-full border transition-all duration-300 group ${
          scrolled 
            ? 'border-gray-200 hover:border-gold-accent text-gray-700 bg-white shadow-sm' 
            : 'border-white/20 hover:border-white/50 text-white bg-black/20 backdrop-blur-md'
        }`}
      >
        <span className="text-lg group-hover:scale-110 transition-transform">{selected.flag}</span>
        <div className="flex flex-col items-start leading-none">
          <span className="text-[11px] font-black tracking-[0.15em] uppercase opacity-70 mb-1">IDIOMA</span>
          <span className="text-[15px] font-black tracking-widest uppercase">{selected.code}</span>
        </div>
        <ChevronDown size={14} className={`transition-transform duration-300 ${isOpen ? 'rotate-180' : ''}`} />
      </button>

      <AnimatePresence>
        {isOpen && (
          <>
            <div className="fixed inset-0 z-40" onClick={() => setIsOpen(false)} />
            <motion.div
              initial={{ opacity: 0, y: 10, scale: 0.95 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 10, scale: 0.95 }}
              className="absolute right-0 mt-3 w-64 max-h-[400px] bg-white/98 backdrop-blur-2xl border border-black/5 rounded-3xl shadow-[0_20px_50px_rgba(0,0,0,0.15)] overflow-hidden z-50 p-2"
            >
              <div className="overflow-y-auto max-h-[380px] custom-scrollbar pr-1">
                {LANGUAGES.map((lang, idx) => (
                  <button
                    key={`${lang.code}-${idx}`}
                    onClick={() => {
                      setSelected(lang);
                      setIsOpen(false);
                    }}
                    className="w-full flex items-center space-x-4 px-4 py-4 hover:bg-gold-accent/10 rounded-2xl transition-all text-left group"
                  >
                    <span className="text-2xl group-hover:scale-110 transition-transform">{lang.flag}</span>
                    <div className="flex flex-col">
                      <span className="text-[13px] font-black uppercase tracking-widest text-coffee-black group-hover:text-gold-accent transition-colors">{lang.label}</span>
                      <span className="text-[10px] text-gray-400 uppercase tracking-tighter group-hover:text-gray-600 transition-colors">{lang.name}</span>
                    </div>
                    {selected.code === lang.code && selected.name === lang.name && (
                      <div className="ml-auto w-2 h-2 rounded-full bg-gold-accent shadow-[0_0_8px_rgba(234,179,8,1)]" />
                    )}
                  </button>
                ))}
              </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>
    </div>
  );
};

// CONFIGURACIÓN DE VIDEOS: Centraliza aquí los nombres de archivo para cada categoría.
const VIDEO_REGISTRY = {
  tostadoras: ['tostadora1-1.mp4', 'tosti2.mp4'],
  trilladoras: [
    'Trilladoraparacafe.mp4',
    'Trilladora- piladora de café precio- 5800USD.mp4'
  ],
  zarandas: ['sese.mp4', 'Seleccionadora.mp4'],
  molinos: ['molino_cafe.mp4', 'Molino.mp4']
};

// NO MODIFICAR ESTA ESTRUCTURA: Define las categorías y sus metadatos
const CATEGORIES = [
  {
    id: 'tostadoras',
    name: 'Tostadoras Tecnificadas',
    icon: Coffee,
    description: 'Control preciso de curvas de tueste con tecnología de flujo de aire térmico de última generación.',
    features: ['Control Digital PID', 'Capacidad 5-12kg', 'Eficiencia Térmica 98%'],
    videos: VIDEO_REGISTRY.tostadoras
  },
  {
    id: 'trilladoras',
    name: 'Trilladoras de Café',
    icon: Settings,
    description: 'Procesamiento de alta velocidad conservando la integridad física del grano para exportación.',
    features: ['120-400 kg/h', 'Baja Emisión de Polvo', 'Separador Densimétrico'],
    videos: VIDEO_REGISTRY.trilladoras
  },
  {
    id: 'zarandas',
    name: 'SELECTOR DE CAFE',
    icon: Droplet,
    description: 'Zarandas de alta precisión para selección por tamaño y densidad de grano pergamino y almendra.',
    features: ['Múltiples Niveles', 'Vibración Controlada', 'Acero AISI 304'],
    videos: VIDEO_REGISTRY.zarandas
  },
  {
    id: 'molinos',
    name: 'Molinos Industriales',
    icon: Zap,
    description: 'Molienda uniforme con refrigeración activa para preservar aceites y aromas delicados.',
    features: ['Micrometría Digital', 'Bajo Calentamiento', 'Cuchillas Especiales'],
    videos: VIDEO_REGISTRY.molinos
  }
];

// Componente para manejar la carga de medios (videos o imágenes) con robustez
const MediaPlayer = ({ src, categoryId, index }: { src: string, categoryId: string, index: number }) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [errorCode, setErrorCode] = useState<number | null>(null);
  
  // Normalizamos la ruta asegurando que tenga el slash inicial y manejando caracteres especiales
  const mediaPath = src.startsWith('/') ? src : `/${src}`;
  const encodedPath = encodeURI(mediaPath);

  const isImage = /\.(webp|jpg|jpeg|png|gif|svg)$/i.test(src);

  return (
    <div className="w-full text-left group">
      <div className="relative overflow-hidden aspect-[16/10] shadow-2xl bg-zinc-900 rounded-3xl border border-white/5">
        {loading && !error && (
          <div className="absolute inset-0 flex items-center justify-center bg-zinc-900/40 backdrop-blur-[2px] z-10">
            <div className="w-8 h-8 border-2 border-coffee-yellow border-t-transparent rounded-full animate-spin"></div>
          </div>
        )}
        
        {isImage ? (
          <img 
            src={encodedPath}
            alt={`Maquinaria ${src}`}
            className={`w-full h-full object-cover transition-opacity duration-700 ${loading ? 'opacity-0' : 'opacity-100'}`}
            onLoad={() => setLoading(false)}
            onError={() => {
              setError(true);
              setLoading(false);
            }}
          />
        ) : (
          <video 
            key={`${categoryId}-${index}-${src}`}
            className={`w-full h-full object-cover transition-opacity duration-700 ${loading ? 'opacity-0' : 'opacity-100'}`}
            autoPlay 
            muted 
            loop 
            playsInline
            onLoadedData={() => setLoading(false)}
            onCanPlay={() => setLoading(false)}
            src={encodedPath}
            onError={(e: any) => {
              const err = e.target.error;
              console.error(`Error de video [${src}]:`, err?.code, err?.message);
              setErrorCode(err?.code || null);
              setError(true);
              setLoading(false);
            }}
          >
            Tu navegador no soporta el elemento de video.
          </video>
        )}

        {error && (
          <div className="absolute inset-0 flex flex-col items-center justify-center bg-zinc-950 p-6 text-center z-20">
            <Settings className="text-zinc-800 mb-3 animate-pulse" size={24} />
            <span className="text-[9px] font-mono text-zinc-500 uppercase tracking-widest leading-relaxed">
              Error de carga {errorCode && `(Código: ${errorCode})`}<br/>
              <span className="text-coffee-yellow/50 italic lowercase">"{src}"</span>
            </span>
            <button 
              onClick={() => { setError(false); setLoading(true); setErrorCode(null); }}
              className="mt-4 px-4 py-1.5 bg-zinc-900 text-zinc-400 text-[9px] rounded-full hover:bg-zinc-800 transition-colors border border-white/5"
            >
              Reintentar
            </button>
          </div>
        )}
        
        <div className="absolute inset-x-0 bottom-0 p-6 bg-gradient-to-t from-black/90 via-black/40 to-transparent opacity-0 group-hover:opacity-100 transition-all duration-500 transform translate-y-2 group-hover:translate-y-0 pointer-events-none">
          <div className="flex items-center space-x-2">
             <div className="w-1.5 h-1.5 rounded-full bg-green-500 animate-pulse" />
             <span className="text-[8px] text-zinc-400 uppercase tracking-widest font-medium">Estado: Operativo</span>
          </div>
        </div>
      </div>
    </div>
  );
};

const FeatureSlider = ({ features }: { features: string[] }) => {
  const containerRef = React.useRef<HTMLDivElement>(null);
  
  // We double the features to create a seamless loop
  const duplicatedFeatures = [...features, ...features];

  return (
    <div className="w-full relative overflow-hidden py-4" ref={containerRef}>
      <motion.div 
        className="flex space-x-5 md:space-x-8 w-max"
        animate={{
          x: [0, "-50%"]
        }}
        transition={{
          x: {
            repeat: Infinity,
            repeatType: "loop",
            duration: 30, // Adjust speed here
            ease: "linear",
          },
        }}
      >
        {duplicatedFeatures.map((f, i) => (
          <div
            key={`${f}-${i}`}
            className="flex-shrink-0 w-[260px] md:w-[380px] flex items-center p-6 md:p-10 rounded-2xl md:rounded-[2.5rem] bg-white border-2 border-coffee-yellow/10 hover:border-coffee-yellow/50 transition-all shadow-sm group select-none"
          >
            <div className="w-1.5 h-1.5 md:w-2.5 md:h-2.5 bg-coffee-yellow rounded-full mr-5 md:mr-10 shadow-[0_0_12px_rgba(234,179,8,0.8)] group-hover:scale-125 transition-transform flex-shrink-0" />
            <span className="text-gray-600 font-medium text-base md:text-xl tracking-wide leading-tight">{f}</span>
          </div>
        ))}
      </motion.div>
    </div>
  );
};

const TrustSlider = ({ items }: { items: any[] }) => {
  const containerRef = React.useRef<HTMLDivElement>(null);
  
  // Double the items for infinite loop
  const duplicatedItems = [...items, ...items];

  return (
    <div className="w-full relative overflow-hidden" ref={containerRef}>
      <motion.div 
        className="flex space-x-12 md:space-x-32 w-max pr-32"
        animate={{
          x: [0, "-50%"]
        }}
        transition={{
          x: {
            repeat: Infinity,
            repeatType: "loop",
            duration: 40, // Adjust speed here
            ease: "linear",
          },
        }}
      >
        {duplicatedItems.map((feature, i) => (
          <div 
            key={i} 
            className="w-[280px] md:w-[480px] space-y-8 md:space-y-12 text-center md:text-left select-none group"
          >
             <div className="text-coffee-yellow flex justify-center md:justify-start">
               <div className="p-5 md:p-8 rounded-full bg-coffee-yellow/5 border border-coffee-yellow/20 shadow-xl shadow-coffee-yellow/5 group-hover:scale-110 transition-transform duration-500">
                 <feature.icon className="w-12 h-12 md:w-20 md:h-20" strokeWidth={1.2} />
               </div>
             </div>
             <div className="space-y-4 md:space-y-6">
                <h4 className="text-xl md:text-3xl font-display font-black text-coffee-black tracking-tighter">{feature.title}</h4>
                <p className="text-gray-800 text-base md:text-2xl font-light leading-relaxed opacity-80">{feature.text}</p>
             </div>
          </div>
        ))}
      </motion.div>
    </div>
  );
};

export default function App() {
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const handleScroll = () => setScrolled(window.scrollY > 50);
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  return (
    <div className="min-h-screen bg-parchment text-coffee-black selection:bg-coffee-yellow selection:text-white bg-gradient-to-br from-parchment via-coffee-cream to-parchment/30">
      {/* Navigation */}
      <nav className={`glass-nav ${scrolled ? 'py-4 bg-white/95 shadow-lg' : 'py-4 md:py-6 bg-transparent border-transparent'}`}>
        <div className="container mx-auto px-6 md:px-12 flex justify-between items-center">
          <div className="flex items-center space-x-4 md:space-x-6">
            <div className={`w-12 h-12 md:w-16 md:h-16 rounded-full border-2 ${scrolled ? 'border-coffee-yellow' : 'border-coffee-yellow/40'} bg-white flex items-center justify-center overflow-hidden p-1.5 md:p-2 flex-shrink-0 shadow-lg shadow-coffee-yellow/20`}>
               <img src="/LOGO.jpg" alt="PalFer Logo" className="w-full h-full object-contain" />
            </div>
            <div className="flex flex-col">
              <span className={`font-display font-black text-lg md:text-3xl tracking-[0.05em] ${scrolled ? 'text-coffee-black' : 'text-white'} leading-none uppercase`}>MAQUINARIAS</span>
              <span className="text-[12px] md:text-[16px] font-display font-bold text-coffee-yellow tracking-[0.5em] uppercase mt-1">PalFer</span>
            </div>
          </div>

          <div className="hidden lg:flex items-center space-x-16">
            {['Inicio', 'Maquinaria', 'Ingeniería', 'Contacto'].map((item) => (
              <a 
                key={item} 
                href={`#${item.toLowerCase()}`}
                className={`text-[11px] font-black uppercase tracking-[0.4em] ${scrolled ? 'text-gray-600 hover:text-gold-accent' : 'text-white/60 hover:text-white'} transition-all`}
              >
                {item}
              </a>
            ))}
          </div>

          <div className="flex items-center space-x-4 md:space-x-8">
            <div className="hidden sm:block">
              <LanguageSelector scrolled={scrolled} />
            </div>
            <a 
              href="https://wa.me/573133374499?text=Hola,%20estoy%20interesado%20en%20recibir%20información%20sobre%20sus%20soluciones%20de%20ingeniería%20para%20café.%20¿Podrían%20asesorarme?"
              target="_blank"
              rel="noopener noreferrer"
              className="hidden md:block px-12 py-5 bg-gold-accent text-coffee-black rounded-full font-black text-[11px] tracking-[0.2em] uppercase hover:scale-105 transition-all shadow-xl shadow-gold-accent/20 active:scale-95"
            >
              Consultar Ahora
            </a>
            <button className={`lg:hidden text-coffee-black`} onClick={() => setIsMenuOpen(!isMenuOpen)}>
              {isMenuOpen ? <X size={32} /> : <Menu size={32} />}
            </button>
          </div>
        </div>

        {/* Mobile Menu Overlay */}
        <AnimatePresence>
          {isMenuOpen && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="lg:hidden bg-white/95 backdrop-blur-2xl border-b border-black/5 overflow-hidden"
            >
              <div className="flex flex-col p-12 space-y-10">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-black uppercase tracking-widest text-gray-400">Seleccionar Región</span>
                  <LanguageSelector scrolled={true} />
                </div>
                {['Inicio', 'Maquinaria', 'Ingeniería', 'Contacto'].map((item) => (
                  <a 
                    key={item} 
                    href={`#${item.toLowerCase()}`}
                    className="text-xl font-display font-bold uppercase tracking-[0.3em] text-gray-500 hover:text-gold-accent"
                    onClick={() => setIsMenuOpen(false)}
                  >
                    {item}
                  </a>
                ))}
                <a 
                  href="https://wa.me/573133374499?text=Hola,%20estoy%20interesado%20en%20recibir%20información%20sobre%20sus%20soluciones%20de%20ingeniería%20para%20café.%20¿Podrían%20asesorarme?"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="px-10 py-5 bg-gold-accent text-coffee-black rounded-full font-black text-xs tracking-[0.2em] uppercase text-center"
                >
                  Consultar Ahora
                </a>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </nav>

      <Hero />

      {/* Categories Section */}
      <section id="maquinaria" className="py-24 md:py-60 px-6 silver-gradient">
        <div className="container mx-auto">
        <div className="max-w-4xl mb-24 md:mb-40 p-8 md:p-12 rounded-[3rem] bg-white/40 backdrop-blur-md border-2 border-coffee-yellow/30 shadow-xl shadow-coffee-yellow/10">
          <div className="text-gold-accent font-mono text-[9px] md:text-[10px] font-black tracking-[0.4em] md:tracking-[0.6em] uppercase mb-8 md:mb-10 flex items-center">
            <span className="w-8 h-[2px] bg-coffee-yellow mr-4"></span>
            Ingeniería de Vanguadia
          </div>
          <h2 className="text-2xl md:text-5xl font-display font-black text-coffee-black leading-tight tracking-tighter mb-8 md:mb-12">
             EQUIPOS INDUSTRIALES
          </h2>
          <p className="text-gray-800 text-lg md:text-3xl font-light leading-relaxed">
             Cada componente es diseñado para maximizar el rendimiento y preservar la pureza sensorial del café.
          </p>
        </div>

        <div className="space-y-32 md:space-y-80">
          {CATEGORIES.map((category, i) => (
            <motion.div 
              key={category.id}
              initial={{ opacity: 0, y: 50 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 1, ease: [0.16, 1, 0.3, 1] }}
              viewport={{ once: true, margin: "-10%" }}
              className="flex flex-col space-y-12"
            >
              {/* Header: Title and Description above all */}
              <div className="max-w-4xl space-y-8">
                <div className="flex items-center space-x-4 md:space-x-6">
                   <div className="w-12 h-12 md:w-20 md:h-20 rounded-2xl md:rounded-3xl bg-gold-accent/10 flex items-center justify-center text-gold-accent shadow-inner">
                      <category.icon size={28} className="md:w-10 md:h-10" />
                   </div>
                   <span className="text-[10px] md:text-xs font-mono text-gray-600 tracking-[0.3em] md:tracking-[0.5em] uppercase font-bold">Serie {category.id.toUpperCase()}</span>
                </div>

                <h3 className="text-xl md:text-4xl font-display font-black text-coffee-black leading-tight tracking-tight">
                  {category.name}
                </h3>

                {/* Video Grid */}
                <div className="w-full py-4">
                  {category.videos.length > 0 ? (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6 md:gap-10">
                      {category.videos.map((src, idx) => (
                        <MediaPlayer 
                           key={idx} 
                           src={src} 
                           categoryId={category.id} 
                           index={idx} 
                        />
                      ))}
                    </div>
                  ) : (
                    <div className="premium-card bg-white border-2 border-black/5 border-dashed p-16 md:p-24 flex flex-col items-center justify-center text-gray-600">
                      <div className="w-16 h-16 md:w-20 md:h-20 rounded-full border-2 border-gray-100 flex items-center justify-center mb-6">
                        <category.icon className="text-gray-200" size={32} />
                      </div>
                      <span className="text-[10px] md:text-xs font-mono tracking-[0.3em] uppercase text-gray-400 text-center">
                        Contenido multimedia en preparación para {category.name}
                      </span>
                    </div>
                  )}
                </div>

                <p className="text-gray-800 text-base md:text-2xl font-light leading-relaxed max-w-3xl">
                  {category.description}
                </p>
              </div>

              {/* Media and Features Content */}
              <div className={`flex flex-col ${i % 2 === 0 ? 'lg:flex-row' : 'lg:flex-row-reverse'} gap-8 md:gap-32 items-start`}>
                {/* Features and Actions */}
                <div className="w-full space-y-8 md:space-y-12">
                  <div className="w-full">
                    <FeatureSlider features={category.features} />
                  </div>

                  <div className="pt-6 md:pt-10 flex flex-wrap items-center gap-6 md:gap-10">
                    <a 
                      href={`https://wa.me/573133374499?text=Hola,%20me%20gustaría%20recibir%20una%20cotización%20detallada%20para%20un%20proyecto%20de%20${encodeURIComponent(category.name)}.%20¿Podrían%20ayudarme?`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="w-full sm:w-auto px-10 md:px-14 py-4 md:py-6 bg-gold-accent text-coffee-black rounded-full font-black text-[9px] md:text-[10px] tracking-[0.2em] md:tracking-[0.3em] uppercase hover:scale-105 transition-all shadow-xl shadow-gold-accent/20 text-center"
                    >
                      Cotizar Proyecto
                    </a>
                    <button className="w-full sm:w-auto text-[9px] md:text-[10px] font-black tracking-[0.2em] md:tracking-[0.4em] uppercase text-gray-600 hover:text-coffee-black transition-all border-b border-transparent hover:border-coffee-black text-center">
                      Ver Detalles
                    </button>
                  </div>
                </div>
              </div>
            </motion.div>
          ))}
        </div>
        </div>
      </section>

      {/* Trust & Engineering */}
      <section className="py-24 md:py-40 border-y border-black/5 silver-gradient">
        <div className="container mx-auto px-6">
          <div className="w-full overflow-hidden">
            <TrustSlider items={[
               { icon: ShieldCheck, title: "Garantía Industrial", text: "Soporte técnico y repuestos originales con cobertura nacional completa." },
               { icon: Wind, title: "Sistemas Térmicos", text: "Eficiencia energética líder en la industria con aislamiento de fibra cerámica." },
               { icon: Globe, title: "Alcance Global", text: "Maquinaria diseñada bajo estándares internacionales para exportadores de café." }
             ]} />
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-24 px-6 border-t-2 border-coffee-yellow/40 silver-gradient">
        <div className="container mx-auto flex flex-col md:flex-row justify-between items-center gap-16">
           <div className="flex items-center space-x-6">
              <div className="w-12 h-12 border-2 border-coffee-yellow rounded-xl flex items-center justify-center overflow-hidden p-1 bg-white shadow-lg shadow-coffee-yellow/20">
                 <img src="/LOGO.jpg" alt="Logo" className="w-full h-full object-contain" />
              </div>
              <span className="font-display font-black text-xl tracking-[0.2em] text-coffee-black">PALFER</span>
           </div>
           <div className="text-[10px] font-mono text-gray-600 tracking-[0.4em] uppercase">
             © 2024 Palfer Maquinarias. Ingenieria del Cafe.
           </div>
           <div className="flex space-x-12">
             {['Instagram', 'Linkedin', 'Catálogo'].map(s => (
               <a key={s} href="#" className="text-[10px] font-black tracking-[0.3em] uppercase text-gray-600 hover:text-gold-accent transition-all">
                 {s}
               </a>
             ))}
           </div>
        </div>
      </footer>
    </div>
  );
}
