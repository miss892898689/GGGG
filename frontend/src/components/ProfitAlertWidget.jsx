import React, { useState, useEffect, useRef } from 'react';
import { SoundOutlined, BellOutlined } from '@ant-design/icons';
import { getHoldings, getRealtimeData } from '../services/api';

const ProfitAlertWidget = () => {
    const [alerts, setAlerts] = useState([]);
    const thresholdHistory = useRef({}); // { code: last_level }
    const audioContextRef = useRef(null);
    const speechQueue = useRef([]);
    const isSpeaking = useRef(false);

    // Initialize AudioContext on first user interaction
    useEffect(() => {
        const initAudio = () => {
            if (!audioContextRef.current) {
                audioContextRef.current = new (window.AudioContext || window.webkitAudioContext)();
            }
        };
        window.addEventListener('click', initAudio);
        return () => window.removeEventListener('click', initAudio);
    }, []);

    const playBeep = () => {
        try {
            const ctx = audioContextRef.current || new (window.AudioContext || window.webkitAudioContext)();
            if (!audioContextRef.current) audioContextRef.current = ctx;
            
            if (ctx.state === 'suspended') {
                ctx.resume();
            }

            const oscillator = ctx.createOscillator();
            const gainNode = ctx.createGain();

            oscillator.connect(gainNode);
            gainNode.connect(ctx.destination);

            oscillator.type = 'sine';
            oscillator.frequency.setValueAtTime(880, ctx.currentTime); // A5
            oscillator.frequency.exponentialRampToValueAtTime(440, ctx.currentTime + 0.5); // Slide down
            gainNode.gain.setValueAtTime(0.1, ctx.currentTime);
            gainNode.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.5);

            oscillator.start();
            oscillator.stop(ctx.currentTime + 0.5);
        } catch (e) {
            console.error("Audio play failed", e);
        }
    };

    const processSpeechQueue = () => {
        if (isSpeaking.current || speechQueue.current.length === 0) return;

        isSpeaking.current = true;
        const text = speechQueue.current.shift();

        if ('speechSynthesis' in window) {
            const utterance = new SpeechSynthesisUtterance(text);
            utterance.lang = 'zh-CN';
            utterance.rate = 1.0;
            utterance.onend = () => {
                isSpeaking.current = false;
                setTimeout(processSpeechQueue, 500); // Small pause between utterances
            };
            window.speechSynthesis.speak(utterance);
        } else {
            isSpeaking.current = false;
        }
    };

    const queueSpeech = (text) => {
        speechQueue.current.push(text);
        processSpeechQueue();
    };

    const triggerAlert = (name, percent) => {
        const text = `${name} 盈利超过百分之${percent}`;
        
        // Sequence: Beep -> Speak -> Speak -> Speak
        playBeep();
        
        // Queue 3 times
        queueSpeech(text);
        queueSpeech(text);
        queueSpeech(text);
    };

    useEffect(() => {
        const fetchData = async () => {
            try {
                const holdingsRes = await getHoldings();
                const holdings = holdingsRes.data || [];
                
                if (holdings.length === 0) {
                    setAlerts([]);
                    return;
                }

                const codes = [...new Set(holdings.map(h => h.stock_code))];
                const marketRes = await getRealtimeData(codes);
                const marketData = marketRes.data || [];

                const currentAlerts = [];

                holdings.forEach(holding => {
                    const stock = marketData.find(s => s.code === holding.stock_code);
                    if (!stock) return;

                    const price = parseFloat(stock.price);
                    const cost = parseFloat(holding.cost_price);

                    if (price > cost) {
                        const profitRate = (price - cost) / cost;
                        const profitPercent = profitRate * 100;

                        // Visual Alert
                        currentAlerts.push({
                            code: holding.stock_code,
                            name: stock.name,
                            profit: profitPercent
                        });

                        // Audio Alert Logic
                        // 0.5% = 0.005
                        // Level = floor(profitPercent / 0.5)
                        const currentLevel = Math.floor(profitPercent / 0.5);
                        const lastLevel = thresholdHistory.current[holding.stock_code] || 0;

                        if (currentLevel > lastLevel && currentLevel >= 1) {
                            triggerAlert(stock.name, (currentLevel * 0.5).toFixed(1));
                            thresholdHistory.current[holding.stock_code] = currentLevel;
                        }
                    } else {
                        // Reset if price falls below cost
                        thresholdHistory.current[holding.stock_code] = 0;
                    }
                });

                setAlerts(currentAlerts);

            } catch (error) {
                console.error("Profit alert check failed:", error);
            }
        };

        fetchData();
        const interval = setInterval(fetchData, 5000); // Check every 5s
        return () => clearInterval(interval);
    }, []);

    if (alerts.length === 0) return null;

    return (
        <div className="glass-widget pulse-alert" style={{ 
            marginBottom: 24, 
            padding: '16px',
            background: 'rgba(255, 95, 95, 0.1)', // Light red (Up color)
            border: '2px solid var(--up-color)',
            backdropFilter: 'blur(10px)',
            borderRadius: '16px',
            // Box shadow handled by pulse animation
        }}>
            <style>
            {`
            @keyframes pulse-red {
                0% { box-shadow: 0 0 0 0 rgba(255, 95, 95, 0.4); }
                70% { box-shadow: 0 0 0 10px rgba(255, 95, 95, 0); }
                100% { box-shadow: 0 0 0 0 rgba(255, 95, 95, 0); }
            }
            .pulse-alert {
                animation: pulse-red 2s infinite;
            }
            `}
            </style>
            <div style={{ 
                display: 'flex', 
                alignItems: 'center', 
                gap: '8px', 
                color: 'var(--up-color)', 
                fontWeight: '900',
                marginBottom: '12px',
                fontFamily: '"Chakra Petch", sans-serif'
            }}>
                <BellOutlined spin /> 盈利提醒
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {alerts.map(alert => (
                    <div key={alert.code} style={{ 
                        display: 'flex', 
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        fontSize: '13px',
                        color: 'var(--text-primary)'
                    }}>
                        <span style={{ fontWeight: 600 }}>{alert.name}</span>
                        <span style={{ 
                            color: 'var(--up-color)', 
                            fontWeight: 'bold',
                            background: 'var(--glass-bg)',
                            padding: '2px 8px',
                            borderRadius: '6px',
                            border: '1px solid var(--up-color)',
                            boxShadow: '0 2px 4px rgba(0,0,0,0.05)'
                        }}>
                            +{alert.profit.toFixed(2)}%
                        </span>
                    </div>
                ))}
            </div>
        </div>
    );
};

export default ProfitAlertWidget;
