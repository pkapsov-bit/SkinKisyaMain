package com.kisiki.kisya;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;

public class SkinLayer extends RenderLayer<AbstractClientPlayer, PlayerModel<AbstractClientPlayer>> {
    public SkinLayer(RenderLayerParent<AbstractClientPlayer, PlayerModel<AbstractClientPlayer>> parent) {
        super(parent);
    }

    static boolean wears(Player player) {
        return player.getItemBySlot(EquipmentSlot.HEAD).is(Kisya.ITEM.get());
    }

    @Override
    public void render(PoseStack pose, MultiBufferSource buffers, int light, AbstractClientPlayer player,
                       float limbSwing, float limbAmount, float partialTick, float age, float yaw, float pitch) {
        if (!wears(player) || player.isInvisible()) return;
        int overlay = LivingEntityRenderer.getOverlayCoords(player, 0f);
        PlayerModel<AbstractClientPlayer> model = getParentModel();

        face(model.head, pose, buffers, light, overlay, player, age, yaw, pitch);
        part("body", model.body, pose, buffers, light, overlay);
        part("rarm", model.rightArm, pose, buffers, light, overlay);
        part("larm", model.leftArm, pose, buffers, light, overlay);
        part("rleg", model.rightLeg, pose, buffers, light, overlay);
        part("lleg", model.leftLeg, pose, buffers, light, overlay);

        // Котик садится рядом, если постоять на месте
        if (ClientEvents.stillTicks(player) > 60) {
            pose.pushPose();
            if (player.isCrouching()) pose.translate(0, -2 / 16f, 0);
            SkinModel.render("cat", pose, buffers, light, overlay);
            pose.popPose();
        }

        Physics ph = Physics.of(player);
        float leg = Math.max(0f, Math.max(model.rightLeg.xRot, model.leftLeg.xRot));

        // Волосы: спина и пряди на груди
        pose.pushPose();
        model.body.translateAndRotate(pose);
        SkinModel.render("hair", pose, buffers, light, overlay, p -> {
            float d = p[1] / 11f;
            float z = Math.max(-0.2f, ph.hairZ.at(d, partialTick));
            p[0] += ph.hairX.at(d, partialTick);
            p[1] -= 0.03f * z * z;
            p[2] += z;
        });
        SkinModel.render("locks", pose, buffers, light, overlay, p -> {
            float d = (p[1] - 1f) / 10f;
            p[0] += ph.hairX.at(d, partialTick) * 0.35f;
            p[2] -= Math.max(0f, ph.hairZ.at(d, partialTick)) * 0.12f; // вперёд, чтобы не утонуть в груди
        });

        // Компас на цепочке
        pose.pushPose();
        pose.translate(3.1f / 16f, 10.4f / 16f, -3.2f / 16f);
        float legFront = Math.max(0f, -model.leftLeg.xRot);
        float swingX = Math.min(0.05f, ph.pitch.at(partialTick) - model.body.xRot - legFront * 0.8f);
        pose.mulPose(Axis.XP.rotation(swingX));
        pose.mulPose(Axis.ZP.rotation(ph.roll.at(partialTick)));
        pose.translate(-3.1f / 16f, -10.4f / 16f, 3.2f / 16f);
        SkinModel.render("compass", pose, buffers, light, overlay);
        pose.popPose();
        pose.popPose();

        // Плащ: висит на поясе, гнётся по всей длине и не даёт ногам пройти насквозь
        pose.pushPose();
        model.body.translateAndRotate(pose);
        pose.translate(0, 11 / 16f, 2.4 / 16f);
        pose.mulPose(Axis.XP.rotation(Math.max(0f, leg * 0.6f - model.body.xRot)));
        SkinModel.render("tail", pose, buffers, light, overlay, p -> {
            float d = (p[1] + 0.6f) / 12.6f;
            float z = Math.max(0f, ph.capeZ.at(d, partialTick)) + leg * 3f * Math.max(0f, d);
            p[0] += ph.capeX.at(d, partialTick);
            p[1] -= 0.04f * z * z;
            p[2] += z;
        });
        pose.popPose();
    }

    private static void face(ModelPart head, PoseStack pose, MultiBufferSource buffers, int light, int overlay,
                             Player player, float age, float yaw, float pitch) {
        part("head", head, pose, buffers, light, overlay);
        part("headglow", head, pose, buffers, LightTexture.FULL_BRIGHT, overlay);

        // Взгляд: глаза идут за поворотом головы и иногда смотрят по сторонам
        float time = age + Math.floorMod(player.getId() * 37, 1000);
        int window = (int) (time / 45f);
        float k = Mth.clamp((time % 45f) / 4f, 0f, 1f);
        float wander = Mth.lerp(k * k * (3 - 2 * k), glance(window - 1), glance(window));
        float dx = Mth.clamp(-yaw / 60f * 0.2f + wander * 0.18f, -0.22f, 0.22f);
        float dy = Mth.clamp(pitch / 60f * 0.12f, -0.12f, 0.12f);
        pose.pushPose();
        head.translateAndRotate(pose);
        pose.translate(dx / 16f, dy / 16f, 0);
        SkinModel.render("iris", pose, buffers, light, overlay);
        pose.popPose();

        // Подвеска под полумесяцем качается
        pose.pushPose();
        head.translateAndRotate(pose);
        float px = -3.6f * 1.08f / 16f, py = -5.8f * 1.08f / 16f, pz = -5.5f * 1.08f / 16f;
        Physics ph = Physics.of(player);
        float partial = age - (int) age;
        pose.translate(px, py, pz);
        pose.mulPose(Axis.XP.rotation(Math.min(0.05f, ph.pitch.at(partial) - head.xRot)));
        pose.mulPose(Axis.ZP.rotation(ph.roll.at(partial)));
        pose.translate(-px, -py, -pz);
        SkinModel.render("dangle", pose, buffers, light, overlay);
        pose.popPose();

        // На Shift счастливые глазки ^^, иначе плавное моргание (каждый третий раз двойное)
        if (player.isCrouching()) {
            part("lid_happy", head, pose, buffers, light, overlay);
            return;
        }
        float t = time % 90f;
        if (t >= 6f && (int) (time / 90f) % 3 == 0) t -= 6f;
        if (t >= 0f && t < 4f) {
            part(t >= 1f && t < 3f ? "lid_closed" : "lid_half", head, pose, buffers, light, overlay);
        }
    }

    private static float glance(int window) {
        float[] looks = {0f, 0f, 1f, 0f, -1f, 0f, 0.5f, -0.5f};
        return looks[Math.floorMod(window * 5 + window / 3, looks.length)];
    }

    private static void part(String name, ModelPart bone, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        pose.pushPose();
        bone.translateAndRotate(pose);
        SkinModel.render(name, pose, buffers, light, overlay);
        pose.popPose();
    }
}
