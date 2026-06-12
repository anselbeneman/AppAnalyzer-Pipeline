import type { FormEvent } from "react";

import { buttonStyle, formStyle, inputStyle, labelStyle, textareaStyle } from "./styles";
import type { FormState } from "./types";

type ApplicationFormProps = {
  form: FormState;
  loading: boolean;
  onFieldChange: (field: keyof FormState, value: string) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
};

export function ApplicationForm({ form, loading, onFieldChange, onSubmit }: ApplicationFormProps) {
  return (
    <form onSubmit={onSubmit} style={formStyle}>
      <label style={labelStyle}>
        Company
        <input value={form.company} onChange={(event) => onFieldChange("company", event.target.value)} style={inputStyle} />
      </label>
      <label style={labelStyle}>
        Role
        <input value={form.role} onChange={(event) => onFieldChange("role", event.target.value)} style={inputStyle} />
      </label>
      <label style={labelStyle}>
        Idempotency Key
        <input value={form.idempotencyKey} onChange={(event) => onFieldChange("idempotencyKey", event.target.value)} style={inputStyle} />
      </label>
      <label style={labelStyle}>
        Job Description
        <textarea value={form.description} onChange={(event) => onFieldChange("description", event.target.value)} style={textareaStyle} />
      </label>
      <label style={labelStyle}>
        Resume Text
        <textarea value={form.resumeText} onChange={(event) => onFieldChange("resumeText", event.target.value)} style={textareaStyle} />
      </label>
      <button disabled={loading} style={{ ...buttonStyle, opacity: loading ? 0.7 : 1 }} type="submit">
        Analyze
      </button>
    </form>
  );
}
