export default function FileField({
  label,
  name,
  onChange,
  error,
  accept,
  required = false,
  fileKey,
}) {
  const inputId = `file-${name}`;

  return (
    <div>
      <label
        htmlFor={inputId}
        className="mb-1 block text-sm font-medium text-slate-700"
      >
        {label}
        {required ? <span className="text-red-600"> *</span> : null}
      </label>
      <input
        key={fileKey}
        id={inputId}
        name={name}
        type="file"
        accept={accept}
        onChange={(event) => onChange(name, event.target.files?.[0] || null)}
        aria-invalid={Boolean(error)}
        aria-describedby={error ? `${inputId}-error` : undefined}
        className="block w-full rounded-lg border border-slate-300 text-sm text-slate-600 file:mr-3 file:border-0 file:bg-blue-50 file:px-3 file:py-2 file:text-blue-700"
      />
      {error ? (
        <p id={`${inputId}-error`} className="mt-1 text-xs text-red-600">
          {error}
        </p>
      ) : null}
    </div>
  );
}

