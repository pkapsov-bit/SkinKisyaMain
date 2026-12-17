package com.kisiki.kisya;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.entity.player.PlayerRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraftforge.client.event.RenderArmEvent;
import net.minecraftforge.client.event.RenderPlayerEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

import java.util.Map;
import java.util.WeakHashMap;

public class ClientEvents {
    private static final Map<Player, Integer> STILL = new WeakHashMap<>();

    static int stillTicks(Player player) {
        return STILL.getOrDefault(player, 0);
    }

    @Mod.EventBusSubscriber(modid = Kisya.ID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
    public static class Setup {
        @SubscribeEvent
        public static void addLayers(EntityRenderersEvent.AddLayers event) {
            for (String skin : event.getSkins()) {
                PlayerRenderer renderer = event.getSkin(skin);
                if (renderer != null) renderer.addLayer(new SkinLayer(renderer));
            }
        }
    }

    @Mod.EventBusSubscriber(modid = Kisya.ID, value = Dist.CLIENT)
    public static class Game {
        /** Прячем обычный скин. Игра сама вернёт видимость частей на следующем кадре. */
        @SubscribeEvent(priority = EventPriority.LOWEST)
        public static void hideVanilla(RenderPlayerEvent.Pre event) {
            if (SkinLayer.wears(event.getEntity())) event.getRenderer().getModel().setAllVisible(false);
        }

        /** Считаем, сколько игрок стоит на месте (для котика). */
        @SubscribeEvent
        public static void stillness(TickEvent.PlayerTickEvent event) {
            Player p = event.player;
            if (event.phase != TickEvent.Phase.END || !p.level().isClientSide) return;
            if (SkinLayer.wears(p)) Physics.tick(p);
            double dx = p.getX() - p.xo;
            double dz = p.getZ() - p.zo;
            boolean still = dx * dx + dz * dz < 1.0E-5 && !p.isPassenger() && !p.isSleeping()
                    && !p.isSwimming() && !p.isFallFlying() && !p.isInWater() && p.onGround();
            if (still) STILL.merge(p, 1, Integer::sum);
            else STILL.remove(p);
        }

        /** Редкие звёздочки вокруг. */
        @SubscribeEvent
        public static void sparkle(TickEvent.PlayerTickEvent event) {
            Player p = event.player;
            if (event.phase != TickEvent.Phase.END || !p.level().isClientSide) return;
            if (!SkinLayer.wears(p) || p.isInvisible() || p.getRandom().nextInt(24) != 0) return;
            Minecraft mc = Minecraft.getInstance();
            if (p == mc.player && mc.options.getCameraType().isFirstPerson()) return;
            p.level().addParticle(ParticleTypes.END_ROD,
                    p.getRandomX(1.2), p.getRandomY(), p.getRandomZ(1.2), 0, 0.008, 0);
        }

        /** Рука от первого лица. */
        @SubscribeEvent
        public static void arm(RenderArmEvent event) {
            AbstractClientPlayer player = event.getPlayer();
            if (!SkinLayer.wears(player)) return;
            event.setCanceled(true);
            PlayerRenderer renderer = (PlayerRenderer) Minecraft.getInstance()
                    .getEntityRenderDispatcher().getRenderer(player);
            PlayerModel<AbstractClientPlayer> model = renderer.getModel();
            model.attackTime = 0f;
            model.crouching = false;
            model.swimAmount = 0f;
            model.setupAnim(player, 0f, 0f, 0f, 0f, 0f);
            boolean right = event.getArm() == HumanoidArm.RIGHT;
            ModelPart bone = right ? model.rightArm : model.leftArm;
            bone.xRot = 0f;
            PoseStack pose = event.getPoseStack();
            pose.pushPose();
            bone.translateAndRotate(pose);
            SkinModel.render(right ? "rarm" : "larm", pose, event.getMultiBufferSource(),
                    event.getPackedLight(), OverlayTexture.NO_OVERLAY);
            pose.popPose();
        }
    }
}
