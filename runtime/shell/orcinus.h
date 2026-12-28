/* Made by make-orcinus.py from the brand drawings. Do not edit: change the drawing and make it again. */
#ifndef O2_ORCINUS_SHAPE_H
#define O2_ORCINUS_SHAPE_H
enum{OS_LINE,OS_FULL,OS_DARK};   /* a line, a filled shape, a hole in one */
typedef struct{unsigned char kind,ends,n;float wide;const float*at;}OrcShape;   /* ends: 1 the first end is round, 2 the last */
static const float orc_body_0[]={0.1702f,0.6917f,0.11f,0.7265f,0.04881f,0.7595f,0.02329f,0.772f,0,0.783f};
static const float orc_body_1[]={0.2131f,0.6095f,0.2311f,0.6254f,0.2488f,0.6417f,0.2825f,0.6746f,0.3155f,0.7083f,0.3458f,0.7384f,0.3759f,0.7686f,0.4048f,0.8f,0.4275f,0.8268f,0.4488f,0.8548f,0.4622f,0.8748f,0.4747f,0.8953f,0.4857f,0.9167f,0.4964f,0.9437f,0.5047f,0.9717f,0.5119f,1};
static const float orc_body_2[]={0.381f,0.7964f,0.3917f,0.7845f};
static const float orc_body_3[]={0.6917f,0.8321f,0.7048f,0.8381f};
static const float orc_body_4[]={0.3964f,0.7905f,0.434f,0.8072f,0.4726f,0.8214f,0.489f,0.8271f,0.5056f,0.8327f,0.5223f,0.8371f,0.5393f,0.8393f,0.5571f,0.8392f,0.5748f,0.8371f,0.5917f,0.8321f,0.6046f,0.8254f,0.6164f,0.8168f,0.6274f,0.8071f,0.6394f,0.7947f,0.65f,0.781f};
static const float orc_body_5[]={0.4381f,0.8417f,0.4726f,0.857f,0.5083f,0.869f,0.5248f,0.8738f,0.5414f,0.8783f,0.5581f,0.8814f,0.575f,0.8821f,0.5929f,0.8804f,0.6106f,0.8766f,0.6274f,0.8702f,0.6457f,0.8598f,0.6619f,0.8464f,0.6715f,0.8357f,0.6798f,0.8238f};
static const float orc_body_6[]={0.6095f,0.7464f,0.6326f,0.7654f,0.6533f,0.7856f,0.6719f,0.8076f,0.689f,0.8321f,0.7038f,0.8579f,0.718f,0.8873f,0.7313f,0.9197f,0.7438f,0.9545f,0.7554f,0.9909f,0.7579f,1};
static const float orc_body_7[]={0.2155f,0.6083f,0.2024f,0.6155f,0.1964f,0.6263f,0.1898f,0.639f,0.1834f,0.6528f,0.1776f,0.6667f,0.173f,0.68f,0.1702f,0.6917f};
static const float orc_body_8[]={0.1702f,0.6917f,0.2083f,0.8262f,0.2385f,0.825f,0.269f,0.8227f,0.2996f,0.8206f,0.3302f,0.8198f,0.3607f,0.8214f};
static const float orc_body_9[]={0.381f,0.7976f,0.3746f,0.8049f,0.3679f,0.8127f,0.3614f,0.8195f,0.3496f,0.8291f,0.3364f,0.8388f,0.3238f,0.8482f,0.3022f,0.8679f,0.2821f,0.8893f};
static const float orc_body_10[]={0.2821f,0.8893f,0.3191f,0.9205f,0.3522f,0.9515f,0.3818f,0.9825f,0.3964f,1};
static const float orc_body_11[]={0.6167f,0.6929f,0.6459f,0.7116f,0.6747f,0.7306f,0.7027f,0.7506f,0.7298f,0.7726f,0.8083f,0.844f,0.7321f,0.85f};
static const float orc_body_12[]={0.7024f,0.8369f,0.8369f,0.8976f,0.8358f,0.9584f,0.8342f,1};
static const float orc_body_13[]={0.7298f,0.7726f,0.757f,0.7843f,0.7841f,0.7975f,0.8111f,0.8111f,0.8381f,0.8239f,0.8598f,0.8328f,0.8823f,0.8413f,0.9049f,0.8501f,0.9265f,0.8599f,0.9464f,0.8714f};
static const float orc_body_14[]={0.9464f,0.8714f,0.971f,0.9087f,0.9929f,0.9477f,1,0.9628f};
static const float orc_body_15[]={0.2155f,0.6083f,0.2374f,0.572f,0.2616f,0.5373f,0.2879f,0.5041f,0.3158f,0.4722f,0.3452f,0.4417f};
static const float orc_body_16[]={0.3452f,0.4417f,0.3378f,0.4112f,0.3296f,0.3842f,0.3206f,0.3604f,0.3105f,0.3391f,0.2992f,0.3199f,0.2865f,0.3022f,0.2723f,0.2855f,0.2564f,0.2694f,0.2387f,0.2533f,0.2189f,0.2367f,0.1969f,0.2191f,0.1726f,0.2f};
static const float orc_body_17[]={0.1726f,0.2f,0.1921f,0.196f,0.2111f,0.1944f,0.2302f,0.1944f,0.25f,0.1951f,0.2832f,0.1976f,0.3188f,0.2021f,0.3561f,0.2084f,0.3947f,0.2165f,0.4341f,0.2263f,0.4737f,0.2377f,0.513f,0.2505f,0.5516f,0.2646f,0.5888f,0.2801f,0.6242f,0.2967f,0.6573f,0.3143f,0.6875f,0.3329f,0.7143f,0.3524f,0.7334f,0.3825f,0.7506f,0.4115f,0.7662f,0.4403f,0.7805f,0.4698f,0.7937f,0.5009f,0.806f,0.5345f,0.8679f,0.6167f,0.8321f,0.6345f,0.7274f,0.7024f,0.619f,0.6738f};
static const float orc_body_18[]={0.3452f,0.4417f,0.36f,0.4285f,0.3735f,0.4166f,0.3865f,0.4059f,0.3997f,0.3961f,0.414f,0.3873f,0.4301f,0.3791f,0.4488f,0.3714f};
static const float orc_body_19[]={0.8333f,0.6339f,0.4762f,0.5208f,0.4719f,0.5199f,0.4682f,0.52f,0.465f,0.5211f,0.4624f,0.5232f,0.4604f,0.5263f,0.4589f,0.5304f,0.4494f,0.5714f,0.4667f,0.6226f,0.4745f,0.6483f,0.4836f,0.6769f,0.4935f,0.7077f,0.5038f,0.7399f,0.5142f,0.7729f,0.5241f,0.8059f,0.5333f,0.8381f,0.5477f,0.8391f,0.5632f,0.838f,0.5787f,0.8348f,0.5933f,0.8296f,0.606f,0.8226f,0.6095f,0.7887f,0.6126f,0.7519f,0.6152f,0.7136f,0.6167f,0.675f,0.7274f,0.7024f};
static const float orc_body_20[]={0.7274f,0.7093f,0.4917f,0.6506f,0.6155f,0.6976f,0.6726f,0.7167f,0.7274f,0.7333f};
static const OrcShape orc_body[]={{OS_LINE,1,5,0.01310f,orc_body_0},{OS_LINE,1,16,0.01310f,orc_body_1},{OS_LINE,3,2,0.00952f,orc_body_2},{OS_LINE,3,2,0.00952f,orc_body_3},{OS_LINE,3,15,0.00952f,orc_body_4},{OS_LINE,3,14,0.00952f,orc_body_5},{OS_LINE,1,11,0.00952f,orc_body_6},{OS_LINE,3,8,0.01310f,orc_body_7},{OS_LINE,3,7,0.00952f,orc_body_8},{OS_LINE,3,9,0.00952f,orc_body_9},{OS_LINE,1,5,0.00952f,orc_body_10},{OS_LINE,3,7,0.01310f,orc_body_11},{OS_LINE,1,4,0.00952f,orc_body_12},{OS_LINE,3,10,0.01310f,orc_body_13},{OS_LINE,1,4,0.01310f,orc_body_14},{OS_LINE,3,6,0.01310f,orc_body_15},{OS_LINE,3,13,0.01310f,orc_body_16},{OS_LINE,3,28,0.01310f,orc_body_17},{OS_LINE,3,8,0.00833f,orc_body_18},{OS_FULL,0,27,0.00000f,orc_body_19},{OS_DARK,0,5,0.00000f,orc_body_20}};
static const float orc_calm_0[]={0.5536f,0.4548f,0.7071f,0.5417f,0.6185f,0.528f};
static const OrcShape orc_calm[]={{OS_FULL,0,3,0.00000f,orc_calm_0}};
static const float orc_closed_0[]={0.556f,0.4857f,0.625f,0.5333f,0.7155f,0.5381f};
static const OrcShape orc_closed[]={{OS_LINE,3,3,0.01548f,orc_closed_0}};
static const float orc_curious_0[]={0.5488f,0.431f,0.7131f,0.5405f,0.6131f,0.5381f,0.5679f,0.4952f};
static const float orc_curious_1[]={0.5369f,0.3905f,0.606f,0.3667f,0.6917f,0.419f};
static const OrcShape orc_curious[]={{OS_FULL,0,4,0.00000f,orc_curious_0},{OS_LINE,3,3,0.01071f,orc_curious_1}};
static const float orc_focused_0[]={0.5512f,0.4762f,0.7095f,0.5429f,0.6345f,0.5321f};
static const float orc_focused_1[]={0.5417f,0.4452f,0.7012f,0.5131f};
static const OrcShape orc_focused[]={{OS_FULL,0,3,0.00000f,orc_focused_0},{OS_LINE,3,2,0.01012f,orc_focused_1}};
static const float orc_happy_0[]={0.5464f,0.4905f,0.5845f,0.45f,0.6607f,0.481f,0.7179f,0.5429f,0.644f,0.5119f,0.5893f,0.4833f};
static const OrcShape orc_happy[]={{OS_FULL,0,6,0.00000f,orc_happy_0}};
static const float orc_smug_0[]={0.5631f,0.4905f,0.7119f,0.5417f,0.6202f,0.5357f};
static const float orc_smug_1[]={0.5393f,0.4643f,0.7155f,0.525f};
static const float orc_smug_2[]={0.5417f,0.4214f,0.606f,0.4f,0.6821f,0.4405f};
static const OrcShape orc_smug[]={{OS_FULL,0,3,0.00000f,orc_smug_0},{OS_LINE,3,2,0.01071f,orc_smug_1},{OS_LINE,3,3,0.00952f,orc_smug_2}};
static const float orc_bored_0[]={0.5679f,0.5f,0.7119f,0.5417f,0.6202f,0.5369f};
static const float orc_bored_1[]={0.5393f,0.4762f,0.7179f,0.5274f};
static const OrcShape orc_bored[]={{OS_FULL,0,3,0.00000f,orc_bored_0},{OS_LINE,3,2,0.01190f,orc_bored_1}};
static const float orc_surprised_0[]={0.544f,0.4f,0.6607f,0.4452f,0.7179f,0.5405f,0.6131f,0.5429f,0.5583f,0.4905f};
static const OrcShape orc_surprised[]={{OS_FULL,0,5,0.00000f,orc_surprised_0}};
static const float orc_singing_0[]={0.556f,0.4857f,0.625f,0.5333f,0.7155f,0.5381f};
static const float orc_singing_1[]={0.544f,0.4381f,0.6012f,0.4262f,0.6655f,0.4619f};
static const OrcShape orc_singing[]={{OS_LINE,3,3,0.01548f,orc_singing_0},{OS_LINE,3,3,0.00952f,orc_singing_1}};
static const float orc_angry_0[]={0.5488f,0.4619f,0.7119f,0.5429f,0.6155f,0.5357f};
static const float orc_angry_1[]={0.5298f,0.4119f,0.706f,0.5083f};
static const OrcShape orc_angry[]={{OS_FULL,0,3,0.00000f,orc_angry_0},{OS_LINE,3,2,0.01548f,orc_angry_1}};
enum{OF_CALM,OF_CLOSED,OF_CURIOUS,OF_FOCUSED,OF_HAPPY,OF_SMUG,OF_BORED,OF_SURPRISED,OF_SINGING,OF_ANGRY,OF_FACES};
static const struct{const OrcShape*s;int n;}orc_face[OF_FACES]={{orc_calm,sizeof orc_calm/sizeof*orc_calm},{orc_closed,sizeof orc_closed/sizeof*orc_closed},{orc_curious,sizeof orc_curious/sizeof*orc_curious},{orc_focused,sizeof orc_focused/sizeof*orc_focused},{orc_happy,sizeof orc_happy/sizeof*orc_happy},{orc_smug,sizeof orc_smug/sizeof*orc_smug},{orc_bored,sizeof orc_bored/sizeof*orc_bored},{orc_surprised,sizeof orc_surprised/sizeof*orc_surprised},{orc_singing,sizeof orc_singing/sizeof*orc_singing},{orc_angry,sizeof orc_angry/sizeof*orc_angry}};
static const float orc_logo_0[]={0.1793f,0.4909f,0.1994f,0.4671f,0.2212f,0.445f,0.2446f,0.4246f,0.2695f,0.406f,0.2958f,0.3894f,0.3232f,0.3749f,0.3517f,0.3625f,0.381f,0.3523f,0.3586f,0.1345f,0.5354f,0.336f,0.5685f,0.3403f,0.6012f,0.3473f,0.6331f,0.3569f,0.6642f,0.3691f,0.6942f,0.3838f,0.7228f,0.4009f,0.75f,0.4203f,0.7754f,0.4419f,0.799f,0.4654f,0.8207f,0.4909f,0.7174f,0.5716f,0.6992f,0.5505f,0.679f,0.5314f,0.6569f,0.5145f,0.6333f,0.4999f,0.6083f,0.4877f,0.5822f,0.4781f,0.5553f,0.4711f,0.5278f,0.4669f,0.5f,0.4655f,0.4722f,0.4669f,0.4447f,0.4711f,0.4178f,0.4781f,0.3917f,0.4877f,0.3667f,0.4999f,0.3431f,0.5145f,0.321f,0.5314f,0.3008f,0.5505f,0.2826f,0.5716f,0.3859f,0.6522f,0.3994f,0.6372f,0.4149f,0.6242f,0.432f,0.6135f,0.4505f,0.6053f,0.4699f,0.5997f,0.4899f,0.5969f,0.5101f,0.5969f,0.5301f,0.5997f,0.5495f,0.6053f,0.568f,0.6135f,0.5851f,0.6242f,0.6006f,0.6372f,0.6141f,0.6522f};
static const float orc_logo_1[]={0.3586f,0.1345f,0.3363f,0.1368f,0.3291f,0.06688f,0.3755f,0.1197f};
static const float orc_logo_2[]={0.1723f,0.4635f,0.04024f,0.4784f,0.1592f,0.5167f,0.2006f,0.6038f,0.2077f,0.4911f};
static const float orc_logo_3[]={0.7211f,0.5043f,0.7097f,0.442f,0.6858f,0.4274f,0.6609f,0.4147f,0.6351f,0.404f,0.6086f,0.3953f,0.5814f,0.3886f,0.6078f,0.4038f,0.6331f,0.4207f,0.6572f,0.4393f,0.6799f,0.4595f,0.7013f,0.4812f,0.7211f,0.5043f};
static const float orc_logo_4[]={0.7776f,0.7414f,0.2215f,0.7414f,0.2047f,0.7431f,0.189f,0.748f,0.1748f,0.7557f,0.1624f,0.7659f,0.1522f,0.7783f,0.1445f,0.7925f,0.1396f,0.8081f,0.1379f,0.8249f,0.1379f,0.9363f,0.1396f,0.9532f,0.1445f,0.9689f,0.1522f,0.983f,0.1624f,0.9954f,0.1748f,1.006f,0.189f,1.013f,0.2047f,1.018f,0.2215f,1.02f,0.7776f,1.02f,0.7946f,1.018f,0.8105f,1.013f,0.8248f,1.005f,0.8373f,0.9951f,0.8476f,0.9826f,0.8554f,0.9683f,0.8604f,0.9524f,0.8621f,0.9354f,0.8621f,0.8258f,0.8604f,0.8088f,0.8554f,0.793f,0.8476f,0.7786f,0.8373f,0.7661f,0.8248f,0.7558f,0.8105f,0.748f,0.7946f,0.7431f,0.7776f,0.7414f};
static const float orc_logo_5[]={0.8064f,0.9354f,0.8049f,0.9446f,0.8008f,0.9524f,0.7946f,0.9587f,0.7867f,0.9627f,0.7776f,0.9642f,0.2215f,0.9642f,0.2127f,0.9628f,0.205f,0.9588f,0.199f,0.9528f,0.1951f,0.9451f,0.1936f,0.9363f,0.1936f,0.8249f,0.1951f,0.8161f,0.199f,0.8085f,0.205f,0.8025f,0.2127f,0.7985f,0.2215f,0.7971f,0.7776f,0.7971f,0.7867f,0.7986f,0.7946f,0.8026f,0.8008f,0.8089f,0.8049f,0.8168f,0.8064f,0.8258f};
static const float orc_logo_6[]={0.7507f,0.9085f,0.7507f,0.8528f,0.2493f,0.8528f,0.2493f,0.9085f};
static const OrcShape orc_logo[]={{OS_LINE,0,54,0.04483f,orc_logo_0},{OS_FULL,0,4,0.00000f,orc_logo_1},{OS_FULL,0,5,0.00000f,orc_logo_2},{OS_FULL,0,13,0.00000f,orc_logo_3},{OS_FULL,0,37,0.00000f,orc_logo_4},{OS_DARK,0,24,0.00000f,orc_logo_5},{OS_FULL,0,4,0.00000f,orc_logo_6}};
enum{OL_SHAPES=7};static const float orc_logo_tall=1.0897f;   /* height by width */
#endif
