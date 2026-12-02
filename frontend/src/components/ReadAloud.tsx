import { useEffect, useState } from "react";
import { useT } from "../i18n";

interface ReadAloudProps {
  text: string;
}

const BCP47: Record<string, string> = { en: "en-IN", hi: "hi-IN", te: "te-IN" };

function pickVoice(lang: string, bcp: string): SpeechSynthesisVoice | undefined {
  const voices = window.speechSynthesis.getVoices();
  return (
    voices.find((v) => v.lang.toLowerCase() === bcp.toLowerCase()) ??
    voices.find((v) => v.lang.toLowerCase().startsWith(lang))
  );
}

/** Reads the report summary aloud with the browser's own voices; nothing is sent anywhere. */
export function ReadAloud({ text }: ReadAloudProps) {
  const { lang, t } = useT();
  const supported = typeof window !== "undefined" && "speechSynthesis" in window;
  const [speaking, setSpeaking] = useState(false);
  const [voiceMissing, setVoiceMissing] = useState(false);

  useEffect(() => {
    return () => {
      window.speechSynthesis?.cancel();
    };
  }, [supported, lang, text]);

  useEffect(() => {
    setSpeaking(false);
    setVoiceMissing(false);
  }, [lang, text]);

  if (!supported) return null;

  function handleClick() {
    if (speaking) {
      window.speechSynthesis.cancel();
      setSpeaking(false);
      return;
    }
    const bcp = BCP47[lang] ?? "en-IN";
    const voice = pickVoice(lang, bcp);
    const anyVoices = window.speechSynthesis.getVoices().length > 0;
    if (!voice && anyVoices && lang !== "en") {
      setVoiceMissing(true);
      return;
    }
    setVoiceMissing(false);
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = bcp;
    if (voice) utterance.voice = voice;
    utterance.onend = () => setSpeaking(false);
    utterance.onerror = () => setSpeaking(false);
    setSpeaking(true);
    window.speechSynthesis.speak(utterance);
  }

  return (
    <>
      <button
        type="button"
        className="btn btn-outline"
        aria-pressed={speaking}
        onClick={handleClick}
      >
        {speaking ? t.listenStop : t.listenSummary}
      </button>
      {voiceMissing && (
        <p className="where-note" role="status">
          {t.listenNoVoice}
        </p>
      )}
    </>
  );
}
