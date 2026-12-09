import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { ChevronLeft, Gamepad2, Save } from "lucide-react";
import { SiteShell } from "@/components/site-shell";
import { apiGetFFSettings, apiSaveFFSettings, type FFDeviceSettings } from "@/lib/api";

export const Route = createFileRoute("/ff-settings")({ component: FFSettingsPage });

const EMPTY: FFDeviceSettings = {
  device_model: "", ram_gb: null, storage_gb: null, refresh_rate_hz: null,
  graphics: "smooth", frame_rate: "high", battery_mode: "balanced",
};

type SensitivityPreset = { title: string; values: [string, number][]; fire: number };
function getSensitivityPreset(model: string, ram: number | null): SensitivityPreset {
  const normalized = model.toLowerCase().replaceAll("-", " ");
  if (normalized.includes("redmi note 13")) return {
    title: "Redmi Note 13 · пресети ҷомеавӣ",
    values: [["Обзор", 161], ["Коллиматор", 155], ["2x прицел", 153], ["4x прицел", 149], ["Снайперский прицел", 102], ["Камераи озод", 125]],
    fire: 42,
  };
  const tier = (ram ?? 4) >= 12 ? "Иҷроиши баланд" : (ram ?? 4) >= 6 ? "Мувозинат" : "Телефони одӣ";
  const values: [string, number][] = (ram ?? 4) >= 12
    ? [["Обзор", 180], ["Коллиматор", 170], ["2x прицел", 160], ["4x прицел", 150], ["Снайперский прицел", 95], ["Камераи озод", 140]]
    : (ram ?? 4) >= 6
      ? [["Обзор", 170], ["Коллиматор", 160], ["2x прицел", 155], ["4x прицел", 145], ["Снайперский прицел", 90], ["Камераи озод", 135]]
      : [["Обзор", 160], ["Коллиматор", 150], ["2x прицел", 145], ["4x прицел", 135], ["Снайперский прицел", 85], ["Камераи озод", 125]];
  return { title: tier + " · пресети умумӣ", values, fire: (ram ?? 4) >= 6 ? 46 : 44 };
}

function FFSettingsPage() {
  const [value, setValue] = useState<FFDeviceSettings>(EMPTY);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    apiGetFFSettings()
      .then((saved) => { if (saved) setValue({ ...EMPTY, ...saved }); })
      .catch(() => setError("Барои нигоҳ доштани танзимот аввал ба аккаунти TAJ DONATOR ворид шавед."))
      .finally(() => setLoading(false));
  }, []);

  function update<K extends keyof FFDeviceSettings>(key: K, next: FFDeviceSettings[K]) {
    setValue((old) => ({ ...old, [key]: next }));
    setNotice("");
  }

  async function save() {
    setSaving(true); setError(""); setNotice("");
    try {
      await apiSaveFFSettings(value);
      setNotice("Танзимот дар аккаунти шумо нигоҳ дошта шуд. Он аз сайт ва Telegram дастрас мешавад.");
    } catch {
      setError("Нигоҳ доштан нашуд. Воридшавӣ ва пайвасти интернетро санҷед.");
    } finally { setSaving(false); }
  }

  const field = "mt-1 min-h-12 w-full rounded-xl border border-line bg-bg px-3 text-sm text-fg";
  const label = "block text-sm font-medium text-muted";

  return (
    <SiteShell>
      <div className="mx-auto max-w-2xl px-4 py-5">
        <Link to="/" className="inline-flex items-center gap-2 text-sm text-muted"><ChevronLeft className="size-4" /> Ба саҳифаи асосӣ</Link>
        <div className="mt-5 flex items-center gap-3">
          <span className="grid size-12 place-items-center rounded-2xl bg-gold/15 text-gold"><Gamepad2 className="size-6" /></span>
          <div><p className="text-xs text-muted">TAJ DONATOR · FREE FIRE</p><h1 className="font-display text-3xl font-semibold">Танзимоти дастгоҳ</h1></div>
        </div>
        <p className="mt-3 text-sm text-muted">Маълумоти телефон ва афзалиятҳои графика/иҷроишро сабт кунед. Ин бахш барои устувории бозӣ, гармшавӣ ва батарея аст — на танзимоти ҳадафгирӣ.</p>
        {loading ? <p className="mt-6 text-sm text-muted">Бор шуда истодааст…</p> : (
          <div className="glass-card mt-5 space-y-4 p-4">
            <div><label className={label}>Модели телефон</label><input className={field} maxLength={100} placeholder="Масалан: Redmi Note 13 4G" value={value.device_model} onChange={(e) => update("device_model", e.target.value)} /></div>
            <div className="grid grid-cols-2 gap-3">
              <div><label className={label}>RAM (GB)</label><input className={field} type="number" min="1" max="64" placeholder="8" value={value.ram_gb ?? ""} onChange={(e) => update("ram_gb", e.target.value ? Number(e.target.value) : null)} /></div>
              <div><label className={label}>Хотира (GB)</label><input className={field} type="number" min="8" max="4096" placeholder="128" value={value.storage_gb ?? ""} onChange={(e) => update("storage_gb", e.target.value ? Number(e.target.value) : null)} /></div>
            </div>
            <div><label className={label}>Басомади экран (Hz)</label><select className={field} value={value.refresh_rate_hz ?? ""} onChange={(e) => update("refresh_rate_hz", e.target.value ? Number(e.target.value) : null)}><option value="">Намедонам</option><option value="60">60 Hz</option><option value="90">90 Hz</option><option value="120">120 Hz</option><option value="144">144 Hz</option><option value="165">165 Hz</option></select></div>
            {value.device_model.trim().length > 1 ? (() => {
              const preset = getSensitivityPreset(value.device_model, value.ram_gb);
              return <section className="rounded-2xl border border-gold/30 bg-bg p-4">
                <div className="flex items-center justify-between gap-2"><h2 className="font-semibold">🎯 Ҳассосияти Free Fire</h2><span className="rounded-full bg-gold/15 px-2 py-1 text-xs text-gold">0–200</span></div>
                <p className="mt-1 text-xs text-muted">{preset.title}</p>
                <div className="mt-3 divide-y divide-line">{preset.values.map(([name, number], index) => <div key={name} className="flex items-center justify-between py-2"><span className="text-sm text-muted">{index + 1}. {name}</span><strong className="text-lg tabular-nums">{number}</strong></div>)}</div>
                <div className="mt-2 flex items-center justify-between rounded-xl bg-gold/10 p-3"><span className="text-sm font-medium">🔥 Тугмаи оташ</span><strong className="text-xl text-gold">{preset.fire}%</strong></div>
                <p className="mt-3 text-xs leading-relaxed text-muted">Ин пресети ибтидоии ҷомеавӣ аст, на танзимоти расмии Garena. Қиматҳоро дар бозӣ санҷед ва мувофиқи дастгоҳ ислоҳ кунед.</p>
              </section>;
            })() : null}
            <div className="border-t border-line pt-4"><h2 className="font-semibold">Графика ва иҷроиш</h2><div className="mt-3 grid grid-cols-2 gap-3">
              <div><label className={label}>Сифати графика</label><select className={field} value={value.graphics} onChange={(e) => update("graphics", e.target.value as FFDeviceSettings["graphics"])}><option value="smooth">Ҳамвор</option><option value="standard">Стандарт</option><option value="high">Баланд</option></select></div>
              <div><label className={label}>Frame rate</label><select className={field} value={value.frame_rate} onChange={(e) => update("frame_rate", e.target.value as FFDeviceSettings["frame_rate"])}><option value="normal">Муқаррарӣ</option><option value="high">Баланд</option><option value="ultra">Ultra (агар дастгирӣ шавад)</option></select></div>
            </div></div>
            <div><label className={label}>Реҷаи батарея/гармшавӣ</label><select className={field} value={value.battery_mode} onChange={(e) => update("battery_mode", e.target.value as FFDeviceSettings["battery_mode"])}><option value="saving">Сарфаи батарея</option><option value="balanced">Мувозинат</option><option value="performance">Иҷроиши баланд</option></select></div>
            <button type="button" disabled={saving} onClick={() => void save()} className="flex min-h-12 w-full items-center justify-center gap-2 rounded-full bg-gold font-semibold text-ink disabled:opacity-60"><Save className="size-4" />{saving ? "Нигоҳ дошта мешавад…" : "Нигоҳ доштани танзимот"}</button>
            {notice ? <p className="text-sm text-emerald-500">{notice}</p> : null}
            {error ? <p className="text-sm text-red-500">{error}</p> : null}
          </div>
        )}
        <p className="mt-4 text-xs leading-relaxed text-muted">Эзоҳ: имконоти FPS ва графика аз модели телефон ва версияи бозӣ вобастаанд. Маълумоти ин бахш расмии Garena нест; пеш аз тавсияи дақиқ, хусусиятҳои дастгоҳро аз истеҳсолкунанда санҷед.</p>
      </div>
    </SiteShell>
  );
}
