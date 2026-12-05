package vn.oralexam.backend.service;

import jakarta.annotation.PreDestroy;
import java.net.URI;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import software.amazon.awssdk.auth.credentials.AwsBasicCredentials;
import software.amazon.awssdk.auth.credentials.StaticCredentialsProvider;
import software.amazon.awssdk.core.sync.RequestBody;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.s3.S3Client;
import software.amazon.awssdk.services.s3.S3Configuration;
import software.amazon.awssdk.services.s3.model.GetObjectRequest;
import software.amazon.awssdk.services.s3.model.PutObjectRequest;
import software.amazon.awssdk.services.s3.presigner.S3Presigner;
import software.amazon.awssdk.services.s3.presigner.model.GetObjectPresignRequest;

/**
 * Stores student practice audio in a private Cloudflare R2 bucket and issues short-lived presigned playback URLs.
 */
@Service
public class R2AudioStorageService {

    public static final String R2_SCHEME = "r2://";

    private final S3Client s3Client;
    private final S3Presigner s3Presigner;
    private final String bucket;
    private final String audioPrefix;
    private final String endpointHost;
    private final Duration presignDuration;

    public R2AudioStorageService(
            @Value("${app.r2.account-id:}") String accountId,
            @Value("${app.r2.access-key-id:}") String accessKeyId,
            @Value("${app.r2.secret-access-key:}") String secretAccessKey,
            @Value("${app.r2.bucket:}") String bucket,
            @Value("${app.r2.audio-prefix:oral-exam-audio}") String audioPrefix,
            @Value("${app.r2.presign-minutes:60}") long presignMinutes
    ) {
        if (isPresent(accountId) && isPresent(accessKeyId) && isPresent(secretAccessKey) && isPresent(bucket)) {
            String trimmedAccountId = accountId.trim();
            URI endpoint = URI.create("https://" + trimmedAccountId + ".r2.cloudflarestorage.com");
            StaticCredentialsProvider credentials = StaticCredentialsProvider.create(
                    AwsBasicCredentials.create(accessKeyId.trim(), secretAccessKey.trim())
            );
            S3Configuration s3Config = S3Configuration.builder()
                    .pathStyleAccessEnabled(true)
                    .build();

            this.s3Client = S3Client.builder()
                    .endpointOverride(endpoint)
                    .region(Region.of("auto"))
                    .credentialsProvider(credentials)
                    .serviceConfiguration(s3Config)
                    .build();
            this.s3Presigner = S3Presigner.builder()
                    .endpointOverride(endpoint)
                    .region(Region.of("auto"))
                    .credentialsProvider(credentials)
                    .serviceConfiguration(s3Config)
                    .build();
            this.bucket = bucket.trim();
            this.endpointHost = endpoint.getHost();
        } else {
            this.s3Client = null;
            this.s3Presigner = null;
            this.bucket = "";
            this.endpointHost = "";
        }
        this.audioPrefix = isPresent(audioPrefix) ? trimSlashes(audioPrefix.trim()) : "oral-exam-audio";
        this.presignDuration = Duration.ofMinutes(Math.max(1L, presignMinutes));
    }

    public boolean isEnabled() {
        return s3Client != null && s3Presigner != null;
    }

    public String uploadAudio(byte[] bytes, String fileName, String contentType) {
        if (!isEnabled()) {
            throw new IllegalStateException("Cloudflare R2 is not configured.");
        }
        String key = audioPrefix.isEmpty() ? fileName : audioPrefix + "/" + fileName;
        String resolvedContentType = isPresent(contentType) ? contentType : "audio/webm";
        PutObjectRequest request = PutObjectRequest.builder()
                .bucket(bucket)
                .key(key)
                .contentType(resolvedContentType)
                .build();
        s3Client.putObject(request, RequestBody.fromBytes(bytes));
        return R2_SCHEME + key;
    }

    public String createPresignedGetUrl(String storedRef) {
        if (!isEnabled() || !isPresent(storedRef) || !storedRef.startsWith(R2_SCHEME)) {
            return storedRef;
        }
        String key = storedRef.substring(R2_SCHEME.length());
        GetObjectRequest getObjectRequest = GetObjectRequest.builder()
                .bucket(bucket)
                .key(key)
                .build();
        GetObjectPresignRequest presignRequest = GetObjectPresignRequest.builder()
                .signatureDuration(presignDuration)
                .getObjectRequest(getObjectRequest)
                .build();
        return s3Presigner.presignGetObject(presignRequest).url().toString();
    }

    /**
     * Converts an R2 presigned URL back into a permanent {@code r2://<key>} reference before persisting to DB.
     */
    public String normalizeForPersistence(String incomingUrl) {
        if (!isPresent(incomingUrl)) {
            return null;
        }
        String trimmed = incomingUrl.trim();
        if (trimmed.startsWith(R2_SCHEME) || !isEnabled()) {
            return trimmed;
        }
        try {
            URI uri = URI.create(trimmed);
            if (endpointHost.equalsIgnoreCase(uri.getHost())) {
                String path = uri.getRawPath();
                String bucketPrefix = "/" + bucket + "/";
                if (path != null && path.startsWith(bucketPrefix)) {
                    String encodedKey = path.substring(bucketPrefix.length());
                    String decodedKey = URLDecoder.decode(encodedKey, StandardCharsets.UTF_8);
                    return R2_SCHEME + decodedKey;
                }
            }
        } catch (IllegalArgumentException ignored) {
            // Keep non-URI or external URLs unchanged.
        }
        return trimmed;
    }

    @PreDestroy
    public void close() {
        if (s3Client != null) {
            s3Client.close();
        }
        if (s3Presigner != null) {
            s3Presigner.close();
        }
    }

    private static boolean isPresent(String value) {
        return value != null && !value.isBlank();
    }

    private static String trimSlashes(String value) {
        int start = 0;
        int end = value.length();
        while (start < end && value.charAt(start) == '/') {
            start++;
        }
        while (end > start && value.charAt(end - 1) == '/') {
            end--;
        }
        return value.substring(start, end);
    }
}
