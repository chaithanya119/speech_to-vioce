// Downsamples mic audio to 16 kHz mono PCM16 and posts ~0.25 s chunks to the main thread.
class PCMProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.ratio = sampleRate / 16000;
    this.phase = 0;
    this.sum = 0;
    this.cnt = 0;
    this.out = [];
  }
  process(inputs) {
    const ch = inputs[0] && inputs[0][0];
    if (!ch) return true;
    for (let i = 0; i < ch.length; i++) {
      this.sum += ch[i];
      this.cnt++;
      this.phase += 1;
      while (this.phase >= this.ratio) {
        this.out.push(this.sum / this.cnt);
        this.sum = 0;
        this.cnt = 0;
        this.phase -= this.ratio;
      }
    }
    if (this.out.length >= 4000) {
      const pcm = new Int16Array(this.out.length);
      for (let i = 0; i < pcm.length; i++) {
        const s = Math.max(-1, Math.min(1, this.out[i]));
        pcm[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
      }
      this.out = [];
      this.port.postMessage(pcm.buffer, [pcm.buffer]);
    }
    return true;
  }
}
registerProcessor("pcm-processor", PCMProcessor);
