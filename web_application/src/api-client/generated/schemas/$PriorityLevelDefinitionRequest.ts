/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $PriorityLevelDefinitionRequest = {
    properties: {
        name_ar: {
            type: 'string',
            isRequired: true,
            maxLength: 60,
            minLength: 1,
        },
        name_en: {
            type: 'string',
            isRequired: true,
            maxLength: 60,
            minLength: 1,
        },
        minimum_urgency_score: {
            type: 'any-of',
            contains: [{
                type: 'number',
                maximum: 1,
            }, {
                type: 'string',
                pattern: '^(?!^[-+.]*$)[+-]?0*(?:\\d{0,1}|(?=[\\d.]{1,4}0*$)\\d{0,1}\\.\\d{0,2}0*$)',
            }],
            isRequired: true,
        },
        trigger_keywords: {
            type: 'array',
            contains: {
                type: 'string',
                maxLength: 40,
            },
        },
        is_fallback_when_assessment_fails: {
            type: 'boolean',
        },
        due_within_days: {
            type: 'any-of',
            contains: [{
                type: 'number',
                maximum: 365,
                minimum: 1,
            }, {
                type: 'null',
            }],
        },
    },
} as const;
