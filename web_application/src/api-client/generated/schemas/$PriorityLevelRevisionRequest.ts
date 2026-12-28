/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $PriorityLevelRevisionRequest = {
    properties: {
        name_ar: {
            type: 'any-of',
            contains: [{
                type: 'string',
                maxLength: 60,
                minLength: 1,
            }, {
                type: 'null',
            }],
        },
        name_en: {
            type: 'any-of',
            contains: [{
                type: 'string',
                maxLength: 60,
                minLength: 1,
            }, {
                type: 'null',
            }],
        },
        minimum_urgency_score: {
            type: 'any-of',
            contains: [{
                type: 'number',
                maximum: 1,
            }, {
                type: 'string',
                pattern: '^(?!^[-+.]*$)[+-]?0*(?:\\d{0,1}|(?=[\\d.]{1,4}0*$)\\d{0,1}\\.\\d{0,2}0*$)',
            }, {
                type: 'null',
            }],
        },
        trigger_keywords: {
            type: 'any-of',
            contains: [{
                type: 'array',
                contains: {
                    type: 'string',
                    maxLength: 40,
                },
            }, {
                type: 'null',
            }],
        },
        is_fallback_when_assessment_fails: {
            type: 'any-of',
            contains: [{
                type: 'boolean',
            }, {
                type: 'null',
            }],
        },
        is_active: {
            type: 'any-of',
            contains: [{
                type: 'boolean',
            }, {
                type: 'null',
            }],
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
