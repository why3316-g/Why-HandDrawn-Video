"""Volcengine Seed TTS 3.0 HTTP adapter for preset narration voices."""
import base64
import json
import math
import subprocess
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

MODEL = 'doubao-seed-tts-3.0'
LEGACY_XIAOHE = 'zh_female_xiaohe_uranus_bigtts'
VOICE_IDS = {
    'dayi': 'multi_male_dayi_v3_uranus_bigtts',
    'xiaohe': 'multi_female_xiaohe_taiwan_v3_uranus_bigtts',
    'yichen': 'multi_male_ruyayichen_v3_uranus_bigtts',
}


class TTSSelectionError(ValueError):
    pass


def voice_id_for(voice, tts_version, legacy_voice_id):
    if tts_version == '2.0':
        return legacy_voice_id
    if tts_version == '3.0' and voice in VOICE_IDS:
        return VOICE_IDS[voice]
    raise TTSSelectionError(f'音色 {voice} 不支持 TTS {tts_version}。')


def synthesize(text, target, *, voice_id, api_key, speed, sample_rate, directive=None):
    if len(text) > 10000:
        raise ValueError('TTS 3.0 accepts up to 10000 characters per full-text request.')
    for program in ('ffmpeg', 'ffprobe'):
        subprocess.run(
            [program, '-version'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            check=True, timeout=10, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )

    body = {
        'text': text,
        'model_id': MODEL,
        'language_code': 'zh',
        'output_format': {'format': 'mp3', 'sample_rate': sample_rate},
        'voice_settings': {'speed': speed},
        'enable_subtitle': True,
    }
    if directive:
        body['instructions'] = [directive]
    request_id = str(uuid4())
    receipt = target.with_suffix('.mp3.json')
    provider = {'request_id': request_id, 'model': MODEL, 'voice_id': voice_id}
    # Reserve the version before submitting. An interrupted request must block a replay.
    with receipt.open('x', encoding='utf-8') as handle:
        json.dump({**provider, 'status': 'submission_pending'}, handle)
    request = Request(
        f'https://voice.cn-beijing.volces.com/api/v3/text-to-speech/{voice_id}/streaming',
        data=json.dumps(body, ensure_ascii=False).encode('utf-8'),
        headers={'X-Api-Key': api_key, 'Content-Type': 'application/json', 'X-Request-Id': request_id},
    )
    try:
        with urlopen(request, timeout=300) as response:
            audio, sentences = read_stream(response, provider)
    except HTTPError as exc:
        receipt.write_text(
            json.dumps({**provider, 'status': 'http_error', 'http_status': exc.code}),
            encoding='utf-8',
        )
        exc.close()
        raise RuntimeError(f'TTS 3.0 HTTP {exc.code}. Request ID {request_id}.') from None
    provider['data'] = {'sentences': sentences}
    receipt.write_text(json.dumps(provider, ensure_ascii=False), encoding='utf-8')
    with target.open('xb') as handle:
        handle.write(audio)
    return provider


def read_stream(response, provider):
    audio = bytearray()
    sentences = []
    closed = False
    for line in response:
        if not line.strip():
            continue
        event = json.loads(line)
        kind = event['event']
        if kind == 'ready':
            provider['session_id'] = event['session_id']
        elif kind == 'audio':
            audio.extend(base64.b64decode(event['audio'], validate=True))
        elif kind == 'alignment':
            words = event['words']
            if not words:
                continue
            for word in words:
                start, end = word['startTime'], word['endTime']
                if not math.isfinite(start) or not math.isfinite(end) or not 0 <= start <= end:
                    raise ValueError('TTS 3.0 returned an invalid word timestamp.')
            sentences.append({
                'text': event['text'], 'words': words,
                'startTime': words[0]['startTime'], 'endTime': words[-1]['endTime'],
            })
        elif kind == 'error':
            raise RuntimeError('TTS 3.0 returned an error event.')
        elif kind == 'final' and event.get('reason') == 'TTS_STREAM_FINAL_REASON_CLOSED':
            closed = True
            break
    if not closed or not audio or not sentences:
        raise ValueError('TTS 3.0 did not return a complete audio stream with word timestamps.')
    return audio, sentences
