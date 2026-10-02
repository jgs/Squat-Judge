import speech_recognition as sr
import time

class NLPVoiceAssistant:
    """
    Automatic Speech Recognition (ASR) module.
    Implements voice command detection for pipeline triggering.
    Uses Google Speech-to-Text API for command transcription.
    """
    
    def __init__(self):
        self.recognizer = sr.Recognizer()
        # Energy threshold set for high-noise environments (400 dB)
        self.recognizer.energy_threshold = 400 
        
    def wait_for_command(self, wake_word="iniciar análisis", language="es-ES", allow_external=False):
        """
        Listens to microphone input until wake word is detected.
        Returns True on successful command recognition, False on abort.
        """
        if not allow_external:
            print('Reconocimiento de voz desactivado: requiere autorización explícita para enviar audio a Google.')
            return False
        print(f"[ASR] Escuchando la orden: '{wake_word}'")
        
        with sr.Microphone() as source:
            # Calibrate ambient noise baseline (1 second)
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
            
            while True:
                try:
                    # Listen for audio input (5 second limit, 1 second timeout)
                    audio = self.recognizer.listen(source, timeout=1, phrase_time_limit=5)
                    
                    # Send to Google STT API for transcription
                    text = self.recognizer.recognize_google(audio, language=language).lower()
                    print(f"[ASR] Orden reconocida: '{text}'")
                    
                    if wake_word in text:
                        print('[ASR] Orden aceptada. Iniciando análisis…')
                        return True
                    elif "parar" in text or "salir" in text:
                        print('[ASR] Orden de parada recibida.')
                        return False
                        
                except sr.WaitTimeoutError:
                    # Timeout waiting for speech. Continue listening.
                    continue
                except sr.UnknownValueError:
                    # Audio present but unintelligible. Continue listening.
                    continue
                except sr.RequestError as e:
                    print(f'[ERROR] No se pudo conectar al servicio de voz: {e}')
                    return False

# --- Testing the module independently ---
if __name__ == "__main__":
    assistant = NLPVoiceAssistant()
    assistant.wait_for_command(wake_word='iniciar análisis', language='es-ES')
