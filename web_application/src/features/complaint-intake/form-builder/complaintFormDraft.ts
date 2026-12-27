import { ComplaintFormFieldType, type ComplaintFormFieldInput, type ComplaintFormFieldResponse } from "../../../api-client/generated";

/** One field while the tenant admin edits the form (FR-09). `key` is null until the field is published. */
export interface DraftFormField {
  draftId: string;
  key: string | null;
  field_type: ComplaintFormFieldType;
  label_ar: string;
  label_en: string;
  is_required: boolean;
}

export function draftOf(fields: ComplaintFormFieldResponse[]): DraftFormField[] {
  return fields.map((field) => ({ draftId: field.key, ...field }));
}

/** A local id for a field not yet published (`crypto.randomUUID` needs HTTPS, which a tenant's address may not have). */
let newFieldNumber = 0;

export function newDraftField(): DraftFormField {
  newFieldNumber += 1;
  return { draftId: `new-field-${newFieldNumber}`, key: null, field_type: ComplaintFormFieldType.TEXT, label_ar: "", label_en: "", is_required: false };
}

/** What `PUT /complaint-form` receives: the fields in order, the published ones with their key. */
export function publicationOf(draft: DraftFormField[]): ComplaintFormFieldInput[] {
  return draft.map(({ key, field_type, label_ar, label_en, is_required }) => ({ key, field_type, label_ar, label_en, is_required }));
}

/** Whether the draft differs from the published fields (order, labels, types, required). */
export function isDraftChanged(draft: DraftFormField[], published: ComplaintFormFieldResponse[]): boolean {
  const normalize = (fields: ComplaintFormFieldInput[]) =>
    JSON.stringify(fields.map((field) => ({ ...field, label_ar: field.label_ar.trim(), label_en: field.label_en.trim() })));
  return normalize(publicationOf(draft)) !== normalize(published);
}

/** The draft with the field at `from` moved to `to`. */
export function moved(draft: DraftFormField[], from: number, to: number): DraftFormField[] {
  const next = [...draft];
  const [field] = next.splice(from, 1);
  next.splice(to, 0, field);
  return next;
}
