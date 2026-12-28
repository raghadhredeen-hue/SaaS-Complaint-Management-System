/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type PriorityLevelDefinitionRequest = {
    name_ar: string;
    name_en: string;
    minimum_urgency_score: (number | string);
    trigger_keywords?: Array<string>;
    is_fallback_when_assessment_fails?: boolean;
    due_within_days?: (number | null);
};

