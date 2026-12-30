import {
  closestCenter,
  DndContext,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
  type Announcements,
  type DragEndEvent,
  type Modifier,
  type UniqueIdentifier,
} from "@dnd-kit/core";
import {
  SortableContext,
  sortableKeyboardCoordinates,
  useSortable,
  verticalListSortingStrategy,
} from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { ArrowDown, ArrowUp, GripVertical, Trash2 } from "lucide-react";
import { useTranslation } from "react-i18next";

import { ComplaintFormFieldType } from "../../../api-client/generated";
import { fieldLimits } from "../../../api-client/schemaLimits";
import { IconButton } from "../../../design-system/IconButton";
import { SelectInput } from "../../../design-system/SelectInput";
import { TextInput } from "../../../design-system/TextInput";
import { formFieldLabel } from "../../../dynamic-form-renderer/formFieldLabel";
import { moved, type DraftFormField } from "./complaintFormDraft";
import styles from "./ComplaintFormBuilder.module.css";

/** A field moves up or down only: a sideways drag never pushes the card (and the page) off the screen. */
const vertically: Modifier = ({ transform }) => ({ ...transform, x: 0 });

interface ComplaintFormBuilderProps {
  fields: DraftFormField[];
  onChange: (fields: DraftFormField[]) => void;
}

/**
 * The fields of the complaint form while the tenant admin edits them (FR-09), in order. A field is moved by its
 * handle (dnd-kit): dragged with the mouse or a finger, or picked up with Space and moved with the arrow keys; its
 * up and down buttons do the same in one step. A published field keeps its type. Nothing is saved here: the page
 * publishes the whole form.
 */
export function ComplaintFormBuilder({ fields, onChange }: ComplaintFormBuilderProps) {
  const { t, i18n } = useTranslation();
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 4 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  );
  const nameOf = (field: DraftFormField, index: number) =>
    formFieldLabel(field, i18n.language).trim() || t("complaintForm.untitledField", { number: index + 1 });
  const positionOf = (id: UniqueIdentifier) => fields.findIndex((field) => field.draftId === id);
  const nameWithId = (id: UniqueIdentifier) => {
    const index = positionOf(id);
    return index >= 0 ? nameOf(fields[index], index) : "";
  };

  const announcements: Announcements = {
    onDragStart: ({ active }) => t("complaintForm.dragAnnouncement.start", { name: nameWithId(active.id), position: positionOf(active.id) + 1 }),
    onDragOver: ({ active, over }) =>
      over ? t("complaintForm.dragAnnouncement.over", { name: nameWithId(active.id), position: positionOf(over.id) + 1 }) : undefined,
    onDragEnd: ({ active, over }) =>
      over ? t("complaintForm.dragAnnouncement.end", { name: nameWithId(active.id), position: positionOf(over.id) + 1 }) : undefined,
    onDragCancel: ({ active }) => t("complaintForm.dragAnnouncement.cancel", { name: nameWithId(active.id) }),
  };

  function dropped({ active, over }: DragEndEvent) {
    if (over && active.id !== over.id) onChange(moved(fields, positionOf(active.id), positionOf(over.id)));
  }

  function change(index: number, values: Partial<DraftFormField>) {
    onChange(fields.map((field, position) => (position === index ? { ...field, ...values } : field)));
  }

  return (
    <DndContext
      sensors={sensors}
      collisionDetection={closestCenter}
      modifiers={[vertically]}
      onDragEnd={dropped}
      accessibility={{ announcements, screenReaderInstructions: { draggable: t("complaintForm.dragInstructions") } }}
    >
      <SortableContext items={fields.map((field) => field.draftId)} strategy={verticalListSortingStrategy}>
        <ol className={styles.fields}>
          {fields.map((field, index) => (
            <SortableFieldCard
              key={field.draftId}
              field={field}
              index={index}
              count={fields.length}
              name={nameOf(field, index)}
              onChange={(values) => change(index, values)}
              onMove={(to) => onChange(moved(fields, index, to))}
              onRemove={() => onChange(fields.filter((_, position) => position !== index))}
            />
          ))}
        </ol>
      </SortableContext>
    </DndContext>
  );
}

interface SortableFieldCardProps {
  field: DraftFormField;
  index: number;
  count: number;
  name: string;
  onChange: (values: Partial<DraftFormField>) => void;
  onMove: (to: number) => void;
  onRemove: () => void;
}

function SortableFieldCard({ field, index, count, name, onChange, onMove, onRemove }: SortableFieldCardProps) {
  const { t } = useTranslation();
  const { attributes, listeners, setNodeRef, setActivatorNodeRef, transform, transition, isDragging } = useSortable({ id: field.draftId });
  const typeOptions = Object.values(ComplaintFormFieldType).map((type) => ({ value: type, label: t(`complaintForm.fieldType.${type}`) }));
  const isPublished = field.key !== null;

  return (
    <li
      ref={setNodeRef}
      style={{ transform: CSS.Transform.toString(transform), transition }}
      className={isDragging ? `${styles.field} ${styles.dragged}` : styles.field}
    >
      <div className={styles.fieldTop}>
        <button
          type="button"
          ref={setActivatorNodeRef}
          className={styles.handle}
          {...attributes}
          {...listeners}
          aria-label={t("complaintForm.drag", { name })}
          title={t("complaintForm.drag", { name })}
        >
          <GripVertical size={18} aria-hidden="true" />
        </button>
        <span className={styles.number}>{t("complaintForm.fieldNumber", { number: index + 1 })}</span>
        <span className={styles.fieldActions}>
          <IconButton icon={ArrowUp} label={t("complaintForm.moveUp", { name })} disabled={index === 0} onClick={() => onMove(index - 1)} />
          <IconButton icon={ArrowDown} label={t("complaintForm.moveDown", { name })} disabled={index === count - 1} onClick={() => onMove(index + 1)} />
          <IconButton icon={Trash2} label={t("complaintForm.remove", { name })} onClick={onRemove} />
        </span>
      </div>
      <div className={styles.fieldInputs}>
        <TextInput label={t("complaintForm.labelAr")} value={field.label_ar} onChange={(value) => onChange({ label_ar: value })} maxLength={fieldLimits.formFieldLabel} required />
        <TextInput label={t("complaintForm.labelEn")} value={field.label_en} onChange={(value) => onChange({ label_en: value })} maxLength={fieldLimits.formFieldLabel} dir="ltr" required />
        {isPublished ? (
          <div className={styles.fixedType}>
            <span className={styles.fixedTypeLabel}>{t("complaintForm.type")}</span>
            <span>{t(`complaintForm.fieldType.${field.field_type}`)}</span>
            <span className={styles.hint}>{t("complaintForm.typeFixed")}</span>
          </div>
        ) : (
          <SelectInput label={t("complaintForm.type")} value={field.field_type} onChange={(value) => onChange({ field_type: value as ComplaintFormFieldType })} options={typeOptions} />
        )}
        <label className={styles.required}>
          <input type="checkbox" className={styles.checkbox} checked={field.is_required} onChange={(event) => onChange({ is_required: event.target.checked })} />
          {t("complaintForm.required")}
        </label>
      </div>
    </li>
  );
}
