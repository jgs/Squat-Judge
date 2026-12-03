"""Órdenes del juez oídas en el audio del vídeo, con un modelo de voz local (Whisper small mediante faster-whisper).

Solo cuenta una orden cuando la palabra aparece aislada, como un grito suelto, y con confianza suficiente: en una
frase («the judge says press») no cuenta. No identifica quién habla. Si no se oye nada, lo dice; no inventa órdenes.
Se ejecuta en un entorno aparte (`.venv-voice`) para no mezclar dependencias.
"""
import argparse
import json
import re
from pathlib import Path

VOCABULARY = {'Press banca': {'start': 'Start', 'press': 'Press', 'rack': 'Rack'},
              'Peso muerto': {'down': 'Down'},
              'Sentadilla': {'squat': 'Squat', 'rack': 'Rack'}}
MIN_CONFIDENCE, MAX_WORDS, EARLY, WORD_SECONDS = .5, 3, .25, .6


def commands_in(segments, exercise, start=0., end=float('inf')):
    """segments: listas de (inicio, palabra, probabilidad). Devuelve las órdenes aisladas dentro del tramo."""
    known, heard = VOCABULARY.get(exercise, {}), []
    for words in segments:
        # Aislada quiere decir que en el grito solo hay órdenes: «don't press» no es la orden «Press».
        if not 0 < len(words) <= MAX_WORDS or not all(re.sub(r'[^a-z]', '', str(word).lower()) in known for _, word, _ in words):
            continue
        for begin, word, probability in words:
            name = known.get(re.sub(r'[^a-z]', '', str(word).lower()))
            if name and probability >= MIN_CONFIDENCE and start <= begin <= end:
                heard.append(dict(command=name, time=round(float(begin), 2), confidence=round(float(probability), 2)))
    return sorted(heard, key=lambda item: item['time'])


def timing_checks(heard, events, exercise):
    """Compara cuándo se oye cada orden con cuándo empieza el movimiento que esa orden autoriza."""
    def first(name):
        return next((item['time'] for item in heard if item['command'] == name), None)
    pairs = {'Press banca': [('Start', 'descent_start_time', 'la bajada'), ('Press', 'press_start_time', 'el empuje')],
             'Peso muerto': [('Down', 'lowering_start_time', 'la bajada de la barra')]}.get(exercise, [])
    checks = []
    for name, key, action in pairs:
        said, moved = first(name), events.get(key)
        if said is None:
            checks.append(dict(command=name, state='unknown', text=f'No se oye la orden «{name}» en el audio.'))
        elif moved is None:
            checks.append(dict(command=name, state='unknown', text=f'Se oye «{name}» en el segundo {said:.1f}, pero no se localiza {action} en la postura.'.replace('.', ',', 1)))
        elif abs(moved-said) < EARLY:
            checks.append(dict(command=name, state='unknown', text=f'La orden «{name}» y {action} coinciden prácticamente a la vez; con esta precisión no se distingue cuál va antes.'))
        elif moved < said:
            checks.append(dict(command=name, state='warn', text=f'Empieza {action} {said-moved:.1f} s antes de la orden «{name}».'.replace('.', ',', 1)))
        else:
            checks.append(dict(command=name, state='ok', text=f'Empieza {action} {moved-said:.1f} s después de la orden «{name}».'.replace('.', ',', 1)))
    return checks


def onset(envelope, rate, begin, end):
    """Afina el inicio de una palabra con la energía del audio: desde el pico del tramo, retrocede hasta que baja al 35 %."""
    import numpy as np
    first, last = max(0, int((begin-.6)*rate)), min(len(envelope), int((end+.1)*rate))
    if last-first < 3:
        return begin
    window = envelope[first:last]
    peak = int(np.argmax(window))
    floor = float(np.percentile(envelope, 20))
    level = floor + .35*(float(window[peak])-floor)
    index = peak
    while index > 0 and window[index-1] >= level:
        index -= 1
    return (first+index)/rate


def transcribe(video, model_name='small'):
    import numpy as np
    from faster_whisper import WhisperModel, decode_audio
    audio = decode_audio(str(video), sampling_rate=16000)
    hop = 320                                           # 20 ms
    frames = len(audio)//hop
    envelope = np.sqrt((audio[:frames*hop].reshape(frames, hop)**2).mean(1)) if frames else np.zeros(0)
    try:                                                # el modelo ya descargado; no se descarga nada sin pedirlo
        model = WhisperModel(model_name, device='cpu', compute_type='int8', local_files_only=True)
    except Exception as error:
        raise RuntimeError('modelo de voz no descargado') from error
    found, _ = model.transcribe(audio, language='en', word_timestamps=True, vad_filter=True, condition_on_previous_text=False)
    # El inicio que da el modelo suele retroceder hasta el silencio anterior: se acota con el final y se afina con la energía.
    return [[(onset(envelope, 16000/hop, max(float(word.start), float(word.end)-WORD_SECONDS), float(word.end)), word.word, float(word.probability))
             for word in segment.words or []] for segment in found]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', nargs='?')
    parser.add_argument('--exercise', choices=sorted(VOCABULARY))
    parser.add_argument('--start', type=float, default=0)
    parser.add_argument('--end', type=float, default=float('inf'))
    parser.add_argument('--output')
    parser.add_argument('--download', action='store_true', help='descarga el modelo de voz (unos 500 MB) y termina')
    args = parser.parse_args()
    if args.download:
        from faster_whisper import WhisperModel
        WhisperModel('small', device='cpu', compute_type='int8')
        print('Modelo de voz disponible.')
        return
    if not (args.video and args.exercise and args.output):
        parser.error('faltan el vídeo, --exercise o --output')
    try:
        heard = commands_in(transcribe(args.video), args.exercise, args.start, args.end)
        result = dict(available=True, heard=heard)
    except Exception as error:
        silent = any(text in str(error).lower() for text in ('no audio', 'audio stream', 'index out of range', 'tuple index', 'stopiteration'))
        absent = 'modelo de voz no descargado' in str(error)
        result = dict(available=False, heard=[], reason='El vídeo no tiene pista de audio.' if silent else
                      'El modelo de voz no está descargado. Ejecuta judge_commands.py --download en el entorno de voz.' if absent else 'No se pudo analizar el audio de este vídeo.')
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    main()
