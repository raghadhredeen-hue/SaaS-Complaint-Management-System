/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export const $AiAnalysisSettingsRevisionRequest = {
    properties: {
        classification_confidence_threshold: {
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
    },
} as const;
