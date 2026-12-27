/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type PriorityLevelResponse = {
    priority_level_id: string;
    name_ar: string;
    name_en: string;
    /**
     * 1 is the most urgent active level; null when inactive.
     */
    urgency_rank: (number | null);
    minimum_urgency_score: number;
    trigger_keywords: Array<string>;
    is_fallback_when_assessment_fails: boolean;
    is_active: boolean;
    due_within_days: (number | null);
};

