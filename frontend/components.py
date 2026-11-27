import streamlit as st
import streamlit.components.v1 as components

def render_custom_css():
    st.markdown("""
        <style>
        /* Base typography & theme refinement */
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');
        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', sans-serif;
        }
        
        /* Smooth fade-in animations for chat components */
        @keyframes nexoraFadeIn {
            from {
                opacity: 0;
                transform: translateY(10px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        @keyframes subtlePulse {
            0% { box-shadow: 0 0 0 0 rgba(139, 92, 246, 0.4); }
            70% { box-shadow: 0 0 0 10px rgba(139, 92, 246, 0); }
            100% { box-shadow: 0 0 0 0 rgba(139, 92, 246, 0); }
        }

        @keyframes gradientShift {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }

        /* Brand Header */
        .brand-container {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 8px 0px 16px 0px;
            border-bottom: 1px solid rgba(128, 128, 128, 0.2);
            margin-bottom: 16px;
            animation: nexoraFadeIn 0.6s ease-out;
        }
        .brand-title {
            font-size: 1.4rem;
            font-weight: 700;
            background: linear-gradient(135deg, #3B82F6 0%, #8B5CF6 50%, #EC4899 100%);
            background-size: 200% 200%;
            animation: gradientShift 6s ease infinite;
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin: 0;
        }
        .brand-subtitle {
            font-size: 0.8rem;
            color: #64748B;
            margin: 0;
        }

        /* Status Pills */
        .status-pill {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 3px 10px;
            border-radius: 9999px;
            font-size: 0.75rem;
            font-weight: 600;
            transition: all 0.25s ease;
        }
        .status-pill:hover {
            transform: scale(1.03);
        }
        .status-online {
            background-color: rgba(16, 185, 129, 0.15);
            color: #10B981;
            border: 1px solid rgba(16, 185, 129, 0.3);
        }
        .status-offline {
            background-color: rgba(239, 68, 68, 0.15);
            color: #EF4444;
            border: 1px solid rgba(239, 68, 68, 0.3);
        }

        /* Welcome Card */
        .welcome-card {
            background: linear-gradient(145deg, rgba(59, 130, 246, 0.07) 0%, rgba(139, 92, 246, 0.07) 50%, rgba(236, 72, 153, 0.05) 100%);
            border: 1px solid rgba(139, 92, 246, 0.3);
            border-radius: 14px;
            padding: 24px;
            margin: 20px 0;
            box-shadow: 0 4px 20px -2px rgba(139, 92, 246, 0.12);
            animation: nexoraFadeIn 0.7s ease-out;
            transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1), box-shadow 0.3s ease;
        }
        .welcome-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 30px rgba(139, 92, 246, 0.2);
            border-color: rgba(139, 92, 246, 0.5);
        }
        
        /* Interactive button styling with hover glow & lift */
        div[data-testid="stButton"] button {
            border-radius: 10px;
            font-weight: 500;
            transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
            position: relative;
            overflow: hidden;
        }
        div[data-testid="stButton"] button:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 16px rgba(99, 102, 241, 0.3);
            border-color: #8B5CF6;
        }
        div[data-testid="stButton"] button:active {
            transform: translateY(0px) scale(0.98);
        }

        /* Chat messages smooth entrance */
        div[data-testid="stChatMessage"] {
            animation: nexoraFadeIn 0.4s ease-out;
            border-radius: 12px;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        div[data-testid="stChatMessage"]:hover {
            box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
        }

        /* Sleek custom scrollbar */
        ::-webkit-scrollbar {
            width: 8px;
            height: 8px;
        }
        ::-webkit-scrollbar-track {
            background: rgba(0, 0, 0, 0.02);
        }
        ::-webkit-scrollbar-thumb {
            background: rgba(139, 92, 246, 0.25);
            border-radius: 4px;
        }
        ::-webkit-scrollbar-thumb:hover {
            background: rgba(139, 92, 246, 0.5);
        }
        </style>
    """, unsafe_allow_html=True)

def render_cursor_animation():
    """Injects high-performance interactive particle canvas and cursor follower onto the parent window."""
    components.html("""
        <script>
        (function() {
            try {
                const parentDoc = window.parent.document || document;
                const parentWin = window.parent || window;

                if (parentDoc.getElementById('nexora-cursor-canvas')) {
                    return; // Avoid multiple canvas instances during Streamlit reruns
                }

                // 1. Create fullscreen non-blocking overlay canvas
                const canvas = parentDoc.createElement('canvas');
                canvas.id = 'nexora-cursor-canvas';
                canvas.style.position = 'fixed';
                canvas.style.top = '0';
                canvas.style.left = '0';
                canvas.style.width = '100vw';
                canvas.style.height = '100vh';
                canvas.style.pointerEvents = 'none'; // Never block clicks, selection, or interactions!
                canvas.style.zIndex = '99999999';
                canvas.style.opacity = '0.92';
                parentDoc.body.appendChild(canvas);

                const ctx = canvas.getContext('2d');
                let width = canvas.width = parentWin.innerWidth;
                let height = canvas.height = parentWin.innerHeight;

                const resizeCanvas = () => {
                    width = canvas.width = parentWin.innerWidth;
                    height = canvas.height = parentWin.innerHeight;
                };
                parentWin.addEventListener('resize', resizeCanvas);

                // 2. Interactive Pointer State
                const pointer = {
                    x: -1000,
                    y: -1000,
                    targetX: -1000,
                    targetY: -1000,
                    haloX: -1000,
                    haloY: -1000,
                    isActive: false
                };

                const particles = [];
                const maxParticles = 65;
                const palette = [
                    'rgba(99, 102, 241, ',   // Indigo
                    'rgba(168, 85, 247, ',  // Purple
                    'rgba(236, 72, 153, ',  // Pink / Magenta
                    'rgba(59, 130, 246, ',   // Sky Blue
                    'rgba(20, 184, 166, '   // Emerald / Cyan
                ];

                class SparkParticle {
                    constructor(x, y, isBurst = false) {
                        this.x = x;
                        this.y = y;
                        this.colorBase = palette[Math.floor(Math.random() * palette.length)];
                        this.size = isBurst ? Math.random() * 3.8 + 1.8 : Math.random() * 2.6 + 1.2;
                        const speed = isBurst ? Math.random() * 4.5 + 2.0 : Math.random() * 1.5 + 0.4;
                        const angle = Math.random() * Math.PI * 2;
                        this.vx = Math.cos(angle) * speed;
                        this.vy = Math.sin(angle) * speed - (isBurst ? 0 : 0.35);
                        this.alpha = 1.0;
                        this.decay = isBurst ? Math.random() * 0.035 + 0.02 : Math.random() * 0.025 + 0.015;
                    }

                    update() {
                        this.x += this.vx;
                        this.y += this.vy;
                        this.alpha -= this.decay;
                        if (this.size > 0.4) this.size -= 0.02;
                    }

                    draw() {
                        if (this.alpha <= 0) return;
                        ctx.save();
                        ctx.beginPath();
                        ctx.arc(this.x, this.y, this.size, 0, Math.PI * 2);
                        ctx.fillStyle = this.colorBase + this.alpha + ')';
                        ctx.shadowBlur = 10;
                        ctx.shadowColor = this.colorBase + '0.85)';
                        ctx.fill();
                        ctx.restore();
                    }
                }

                function spawnBurst(x, y, count = 18) {
                    for (let i = 0; i < count; i++) {
                        particles.push(new SparkParticle(x, y, true));
                    }
                }

                function onPointerMove(e) {
                    let clientX, clientY;
                    if (e.touches && e.touches.length > 0) {
                        clientX = e.touches[0].clientX;
                        clientY = e.touches[0].clientY;
                    } else {
                        clientX = e.clientX;
                        clientY = e.clientY;
                    }

                    pointer.targetX = clientX;
                    pointer.targetY = clientY;
                    pointer.isActive = true;

                    // Emit subtle glowing stardust particles along cursor path
                    if (particles.length < maxParticles) {
                        particles.push(new SparkParticle(
                            clientX + (Math.random() - 0.5) * 5,
                            clientY + (Math.random() - 0.5) * 5
                        ));
                        if (Math.random() > 0.45) {
                            particles.push(new SparkParticle(clientX, clientY));
                        }
                    }
                }

                function onPointerDown(e) {
                    let clientX, clientY;
                    if (e.touches && e.touches.length > 0) {
                        clientX = e.touches[0].clientX;
                        clientY = e.touches[0].clientY;
                    } else {
                        clientX = e.clientX;
                        clientY = e.clientY;
                    }
                    spawnBurst(clientX, clientY, 20);
                }

                parentDoc.addEventListener('mousemove', onPointerMove, { passive: true });
                parentDoc.addEventListener('touchmove', onPointerMove, { passive: true });
                parentDoc.addEventListener('mousedown', onPointerDown, { passive: true });
                parentDoc.addEventListener('touchstart', onPointerDown, { passive: true });

                // 3. Animation Loop using requestAnimationFrame
                function animate() {
                    ctx.clearRect(0, 0, width, height);

                    // Smooth cursor follower ring (Halo effect)
                    if (pointer.targetX > -100) {
                        pointer.haloX += (pointer.targetX - pointer.haloX) * 0.2;
                        pointer.haloY += (pointer.targetY - pointer.haloY) * 0.2;

                        // Outer glowing trailing ring
                        ctx.save();
                        ctx.beginPath();
                        ctx.arc(pointer.haloX, pointer.haloY, 17, 0, Math.PI * 2);
                        ctx.strokeStyle = 'rgba(139, 92, 246, 0.42)';
                        ctx.lineWidth = 1.6;
                        ctx.shadowBlur = 10;
                        ctx.shadowColor = 'rgba(139, 92, 246, 0.65)';
                        ctx.stroke();

                        // Center glowing cursor dot
                        ctx.beginPath();
                        ctx.arc(pointer.targetX, pointer.targetY, 3.2, 0, Math.PI * 2);
                        ctx.fillStyle = 'rgba(236, 72, 153, 0.85)';
                        ctx.shadowBlur = 8;
                        ctx.shadowColor = 'rgba(236, 72, 153, 1)';
                        ctx.fill();
                        ctx.restore();
                    }

                    // Update & render stardust particles
                    for (let i = particles.length - 1; i >= 0; i--) {
                        const p = particles[i];
                        p.update();
                        p.draw();
                        if (p.alpha <= 0) {
                            particles.splice(i, 1);
                        }
                    }

                    // Dynamic constellation links between adjacent particles
                    for (let i = 0; i < particles.length; i++) {
                        for (let j = i + 1; j < particles.length; j++) {
                            const dx = particles[i].x - particles[j].x;
                            const dy = particles[i].y - particles[j].y;
                            const dist = Math.sqrt(dx * dx + dy * dy);
                            if (dist < 42) {
                                ctx.save();
                                ctx.beginPath();
                                ctx.moveTo(particles[i].x, particles[i].y);
                                ctx.lineTo(particles[j].x, particles[j].y);
                                ctx.strokeStyle = `rgba(168, 85, 247, ${0.28 * (1 - dist / 42)})`;
                                ctx.lineWidth = 0.8;
                                ctx.stroke();
                                ctx.restore();
                            }
                        }
                    }

                    parentWin.requestAnimationFrame(animate);
                }

                parentWin.requestAnimationFrame(animate);

            } catch (err) {
                console.warn('Interactive cursor animation notice:', err);
            }
        })();
        </script>
    """, height=0, width=0)

def render_sidebar_header(api_online: bool, db_online: bool, ai_ready: bool = False, ai_model: str = "gemini-2.5-flash"):
    with st.sidebar:
        st.markdown("""
            <div class="brand-container">
                <div style="font-size: 1.8rem;">✨</div>
                <div>
                    <h1 class="brand-title">NEXORA AI</h1>
                    <p class="brand-subtitle">Multimodal RAG Companion</p>
                </div>
            </div>
        """, unsafe_allow_html=True)
        
        # System Health Indicators
        c1, c2 = st.columns(2)
        with c1:
            if api_online:
                st.markdown('<div class="status-pill status-online">● Backend API</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="status-pill status-offline">○ API Offline</div>', unsafe_allow_html=True)
        with c2:
            if db_online:
                st.markdown('<div class="status-pill status-online">● DB Active</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="status-pill status-offline">○ DB Offline</div>', unsafe_allow_html=True)

        if ai_ready:
            st.markdown(f'<div class="status-pill status-online" style="margin-top:6px; width:100%; text-align:center;">⚡ Gemini Active ({ai_model})</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="status-pill status-offline" style="margin-top:6px; width:100%; text-align:center;">○ Set GEMINI_API_KEY</div>', unsafe_allow_html=True)

        st.markdown("<hr style='margin: 12px 0; opacity: 0.2;'/>", unsafe_allow_html=True)
