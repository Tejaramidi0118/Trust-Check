import { useEffect, useState } from 'react';

interface ImageDetails {
  preview: string;
  width?: number;
  height?: number;
  hash?: string;
  previewError?: string;
  hashError?: string;
}

export function LocalImageReview({ file }: { file: File }) {
  const [open, setOpen] = useState(false);
  const [details, setDetails] = useState<ImageDetails | null>(null);

  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    const preview = URL.createObjectURL(file);
    setDetails(null);
    const image = new Image();
    image.src = preview;
    const dimensions = image.decode().then(() => ({ width: image.naturalWidth, height: image.naturalHeight }));
    const fingerprint = (async () => {
      if (!globalThis.crypto?.subtle) throw new Error('Secure hashing unavailable');
      const hash = await crypto.subtle.digest('SHA-256', await file.arrayBuffer());
      return Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2, '0')).join('');
    })();
    void Promise.allSettled([dimensions, fingerprint]).then(([size, hash]) => {
      if (cancelled) return;
      setDetails({
        preview,
        ...(size.status === 'fulfilled' ? size.value : { previewError: 'This browser could not decode the image. The file may be damaged or use an unsupported format.' }),
        ...(hash.status === 'fulfilled' ? { hash: hash.value } : { hashError: 'The file fingerprint could not be calculated in this browser.' }),
      });
    });
    return () => { cancelled = true; image.src = ''; URL.revokeObjectURL(preview); };
  }, [file, open]);

  return <details className="mt-3 rounded-xl border border-blue-100 bg-blue-50/40 p-3" onToggle={event => setOpen(event.currentTarget.open)}>
    <summary className="cursor-pointer text-sm font-medium text-primary">Inspect image on this device</summary>
    {open && <div className="mt-3 space-y-3 text-sm">
      <p className="text-xs text-muted-foreground">Local preview only. This check does not upload your image.</p>
      {!details ? <p role="status">Reading image details…</p> : <>
        {details.previewError ? <p role="status" className="text-amber-800">{details.previewError}</p> : <>
          <img src={details.preview} alt={`Selected evidence: ${file.name}`} className="max-h-64 w-full rounded-lg bg-white object-contain" />
          <p>{details.width} × {details.height} pixels · {file.type || 'Unknown file type'}</p>
        </>}
        <div><p className="font-medium">SHA-256 file fingerprint</p>{details.hash ? <code className="mt-1 block select-all break-all text-xs leading-5">{details.hash}</code> : <p role="status">{details.hashError}</p>}</div>
        <p className="text-xs leading-5 text-muted-foreground">A matching fingerprint identifies identical file bytes. It does not establish who created the image or whether its contents are authentic.</p>
      </>}
      <p className="rounded-lg border bg-white p-3 text-xs leading-5"><strong>File details only.</strong> Dimensions, file type and a fingerprint do not prove an image is real or AI-generated. Review its original source, date and context alongside the claim.</p>
    </div>}
  </details>;
}
