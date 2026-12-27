/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $PriorityLevelResponse = {
    properties: {
        priority_level_id: {
            type: 'string',
            isRequired: true,
            format: 'uuid',
        },
        name_ar: {
            type: 'string',
            isRequired: true,
        },
        name_en: {
            type: 'string',
            isRequired: true,
        },
        urgency_rank: {
            type: 'any-of',
            description: `1 is the most urgent active level; null when inactive.`,
            contains: [{
                type: 'number',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
        minimum_urgency_score: {
            type: 'number',
            isRequired: true,
        },
        trigger_keywords: {
            type: 'array',
            contains: {
                type: 'string',
            },
            isRequired: true,
        },
        is_fallback_when_assessment_fails: {
            type: 'boolean',
            isRequired: true,
        },
        is_active: {
            type: 'boolean',
            isRequired: true,
        },
        due_within_days: {
            type: 'any-of',
            contains: [{
                type: 'number',
            }, {
                type: 'null',
            }],
            isRequired: true,
        },
    },
} as const;
