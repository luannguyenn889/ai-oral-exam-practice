package vn.oralexam.backend.service;

import com.cloudinary.Cloudinary;
import com.cloudinary.utils.ObjectUtils;
import java.io.IOException;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

/**
 * Uploads student practice audio recordings to Cloudinary when credentials are configured.
 */
@Service
public class CloudinaryAudioStorageService {

    private final Cloudinary cloudinary;
    private final String audioFolder;

    public CloudinaryAudioStorageService(
            @Value("${app.cloudinary.cloud-name:}") String cloudName,
            @Value("${app.cloudinary.api-key:}") String apiKey,
            @Value("${app.cloudinary.api-secret:}") String apiSecret,
            @Value("${app.cloudinary.audio-folder:oral-exam-audio}") String audioFolder
    ) {
        if (isPresent(cloudName) && isPresent(apiKey) && isPresent(apiSecret)) {
            this.cloudinary = new Cloudinary(ObjectUtils.asMap(
                    "cloud_name", cloudName.trim(),
                    "api_key", apiKey.trim(),
                    "api_secret", apiSecret.trim(),
                    "secure", true
            ));
        } else {
            this.cloudinary = null;
        }
        this.audioFolder = isPresent(audioFolder) ? audioFolder.trim() : "oral-exam-audio";
    }

    public boolean isEnabled() {
        return cloudinary != null;
    }

    public String uploadAudio(byte[] bytes, String publicId) throws IOException {
        if (cloudinary == null) {
            throw new IllegalStateException("Cloudinary is not configured.");
        }
        Map<?, ?> uploadResult = cloudinary.uploader().upload(
                bytes,
                ObjectUtils.asMap(
                        "resource_type", "video",
                        "folder", audioFolder,
                        "public_id", publicId
                )
        );
        Object secureUrl = uploadResult.get("secure_url");
        if (secureUrl == null || secureUrl.toString().isBlank()) {
            throw new IOException("Cloudinary did not return a secure_url.");
        }
        return secureUrl.toString();
    }

    private static boolean isPresent(String value) {
        return value != null && !value.isBlank();
    }
}
